import os
import sys
import time
import threading
import subprocess
import statistics

ITERATIONS = 100
DOCKER_IMAGE = "mcp-server-secure:latest"
CONTAINER_NAME_BASE = "mcp-bench-base"
CONTAINER_NAME_DEFD = "mcp-bench-defd"

def cleanup_containers():
    subprocess.run(f"docker rm -f {CONTAINER_NAME_BASE} {CONTAINER_NAME_DEFD}", 
                   shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def start_container(env_name, mode):
    print(f"[+] Starting Daemon Container for: {env_name}...")
    if mode == "baseline":
        cmd = [
            "docker", "run", "-d", "--name", CONTAINER_NAME_BASE,
            "-v", f"{os.getcwd()}:/app:ro",
            "-w", "/app",
            DOCKER_IMAGE,
            "tail", "-f", "/dev/null"
        ]
    else:
        cmd = [
            "docker", "run", "-d", "--name", CONTAINER_NAME_DEFD,
            "--security-opt", "apparmor=docker-mcp-sandbox",
            "--security-opt", "no-new-privileges:true",
            "--cap-drop=ALL",
            "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
            "--tmpfs", "/root:rw,noexec,nosuid,size=16m",
            "-v", f"{os.getcwd()}:/app:ro",
            "-w", "/app",
            DOCKER_IMAGE,
            "tail", "-f", "/dev/null"
        ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    time.sleep(1)

class ResourceMonitor(threading.Thread):
    """백그라운드에서 docker stats를 통해 CPU(%)와 RAM(MB)을 실시간 수집"""
    def __init__(self, container_name):
        super().__init__()
        self.container_name = container_name
        self.running = True
        self.cpu_samples = []
        self.mem_samples = []

    def run(self):
        while self.running:
            try:
                out = subprocess.check_output(
                    ["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}},{{.MemUsage}}", self.container_name],
                    stderr=subprocess.DEVNULL
                ).decode("utf-8").strip()
                
                if out:
                    cpu_str, mem_str = out.split(",")
                    cpu_val = float(cpu_str.replace("%", "").strip())
                    # "24.5MiB / 3.8GiB" 형태에서 앞부분 추출
                    mem_used_str = mem_str.split("/")[0].strip()
                    if "GiB" in mem_used_str:
                        mem_val = float(mem_used_str.replace("GiB", "")) * 1024
                    elif "MiB" in mem_used_str:
                        mem_val = float(mem_used_str.replace("MiB", ""))
                    elif "KiB" in mem_used_str:
                        mem_val = float(mem_used_str.replace("KiB", "")) / 1024
                    else:
                        mem_val = 0.0
                    
                    self.cpu_samples.append(cpu_val)
                    self.mem_samples.append(mem_val)
            except Exception:
                pass
            time.sleep(0.5)

    def stop(self):
        self.running = False

def run_full_bench(container_name, env_name):
    print(f"\n[+] Benchmarking Latency + CPU/RAM ({ITERATIONS} iterations) on [{container_name}]")
    latencies = []
    exec_cmd = ["docker", "exec", container_name, "python3", "test_pinpoint_client.py"]

    # Warm-up 5회
    for _ in range(5):
        subprocess.run(exec_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 리소스 모니터 시작
    monitor = ResourceMonitor(container_name)
    monitor.start()

    # 100회 연속 실행
    for i in range(1, ITERATIONS + 1):
        start = time.perf_counter()
        subprocess.run(exec_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elapsed = (time.perf_counter() - start) * 1000
        latencies.append(elapsed)

        sys.stdout.write(f"\r    Iter {i}/{ITERATIONS}: {elapsed:.2f} ms")
        sys.stdout.flush()

    monitor.stop()
    monitor.join()
    print()

    sorted_lat = sorted(latencies)
    trim_count = int(ITERATIONS * 0.05)
    trimmed_lat = sorted_lat[trim_count:-trim_count]

    return {
        "avg_lat": statistics.mean(trimmed_lat),
        "p95_lat": statistics.quantiles(sorted_lat, n=20)[18],
        "min_lat": min(sorted_lat),
        "avg_cpu": statistics.mean(monitor.cpu_samples) if monitor.cpu_samples else 0.0,
        "peak_cpu": max(monitor.cpu_samples) if monitor.cpu_samples else 0.0,
        "avg_mem": statistics.mean(monitor.mem_samples) if monitor.mem_samples else 0.0,
        "peak_mem": max(monitor.mem_samples) if monitor.mem_samples else 0.0,
    }

def print_results(base, defd):
    def calc_diff(b, d):
        return ((d - b) / b) * 100 if b > 0 else 0.0

    print("\n" + "="*80)
    print("   MCP 커널 샌드박스 종합 성능 벤치마크 (Latency + CPU + Memory)")
    print("="*80)
    print(f"{'Metric':<25} | {'Baseline':<15} | {'Defended':<15} | {'Overhead (%)':<12}")
    print("-" * 80)
    print(f"{'Avg Tool Latency (ms)':<25} | {base['avg_lat']:<15.2f} | {defd['avg_lat']:<15.2f} | {calc_diff(base['avg_lat'], defd['avg_lat']):<+11.2f}%")
    print(f"{'p95 Tool Latency (ms)':<25} | {base['p95_lat']:<15.2f} | {defd['p95_lat']:<15.2f} | {calc_diff(base['p95_lat'], defd['p95_lat']):<+11.2f}%")
    print(f"{'Min Tool Latency (ms)':<25} | {base['min_lat']:<15.2f} | {defd['min_lat']:<15.2f} | {calc_diff(base['min_lat'], defd['min_lat']):<+11.2f}%")
    print("-" * 80)
    print(f"{'Avg CPU Usage (%)':<25} | {base['avg_cpu']:<15.2f} | {defd['avg_cpu']:<15.2f} | {calc_diff(base['avg_cpu'], defd['avg_cpu']):<+11.2f}%")
    print(f"{'Peak CPU Usage (%)':<25} | {base['peak_cpu']:<15.2f} | {defd['peak_cpu']:<15.2f} | {calc_diff(base['peak_cpu'], defd['peak_cpu']):<+11.2f}%")
    print(f"{'Avg Memory Usage (MB)':<25} | {base['avg_mem']:<15.2f} | {defd['avg_mem']:<15.2f} | {calc_diff(base['avg_mem'], defd['avg_mem']):<+11.2f}%")
    print(f"{'Peak Memory Usage (MB)':<25} | {base['peak_mem']:<15.2f} | {defd['peak_mem']:<15.2f} | {calc_diff(base['peak_mem'], defd['peak_mem']):<+11.2f}%")
    print("="*80)

if __name__ == "__main__":
    cleanup_containers()
    try:
        start_container("Baseline (Native Docker)", "baseline")
        base_res = run_full_bench(CONTAINER_NAME_BASE, "Baseline")

        start_container("Defended Sandbox (AppArmor+Seccomp)", "defended")
        defd_res = run_full_bench(CONTAINER_NAME_DEFD, "Defended")

        print_results(base_res, defd_res)
    finally:
        print("\n[+] Cleaning up test containers...")
        cleanup_containers()
