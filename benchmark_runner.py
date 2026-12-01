import os
import sys
import time
import subprocess
import statistics

ITERATIONS = 100  
DOCKER_IMAGE = "mcp-server-secure:latest"
CONTAINER_NAME_BASE = "mcp-bench-base"
CONTAINER_NAME_DEFD = "mcp-bench-defd"

def cleanup_containers():
    """기존 잔여 벤치마크 컨테이너 강제 정리"""
    subprocess.run(f"docker rm -f {CONTAINER_NAME_BASE} {CONTAINER_NAME_DEFD}", 
                   shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def start_container(env_name, mode):
    """컨테이너를 백그라운드 데몬(-d)으로 1회 상주 구동"""
    print(f"[+] Starting Daemon Container for: {env_name}...")
    
    if mode == "baseline":
        cmd = [
            "docker", "run", "-d", "--name", CONTAINER_NAME_BASE,
            "-v", f"{os.getcwd()}:/app:ro",
            "-w", "/app",
            DOCKER_IMAGE,
            "tail", "-f", "/dev/null"  
        ]
    else:  # defended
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

def run_tool_bench(container_name, env_name):
    """상주 중인 컨테이너 내부로 test_pinpoint_client.py 툴 실행 명령만 연속 전달"""
    print(f"\n[+] Benchmarking Pure Tool Execution ({ITERATIONS} iterations) on [{container_name}]")
    latencies = []

    exec_cmd = ["docker", "exec", container_name, "python3", "test_pinpoint_client.py"]
    for _ in range(5):
        subprocess.run(exec_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for i in range(1, ITERATIONS + 1):
        start = time.perf_counter()
        subprocess.run(exec_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elapsed = (time.perf_counter() - start) * 1000  # ms
        latencies.append(elapsed)

        sys.stdout.write(f"\r    Iter {i}/{ITERATIONS}: {elapsed:.2f} ms")
        sys.stdout.flush()

    print()

    sorted_lat = sorted(latencies)
    trim_count = int(ITERATIONS * 0.05)
    trimmed_lat = sorted_lat[trim_count:-trim_count] if trim_count > 0 else sorted_lat

    return {
        "avg": statistics.mean(trimmed_lat),
        "p95": statistics.quantiles(sorted_lat, n=20)[18],
        "min": min(sorted_lat),
        "max": max(sorted_lat),
        "raw": latencies
    }

def print_results(base, defd):
    avg_diff = ((defd['avg'] - base['avg']) / base['avg']) * 100
    p95_diff = ((defd['p95'] - base['p95']) / base['p95']) * 100
    min_diff = ((defd['min'] - base['min']) / base['min']) * 100

    print("\n" + "="*75)
    print("   MCP 커널 샌드박스 Pure Tool Execution Overhead")
    print("="*75)
    print(f"{'Metric':<25} | {'Baseline (ms)':<15} | {'Defended (ms)':<15} | {'Overhead (%)':<10}")
    print("-" * 75)
    print(f"{'Avg Pure Tool Latency':<25} | {base['avg']:<15.2f} | {defd['avg']:<15.2f} | {avg_diff:<+10.2f}%")
    print(f"{'p95 Pure Tool Latency':<25} | {base['p95']:<15.2f} | {defd['p95']:<15.2f} | {p95_diff:<+10.2f}%")
    print(f"{'Min Pure Tool Latency':<25} | {base['min']:<15.2f} | {defd['min']:<15.2f} | {min_diff:<+10.2f}%")
    print(f"{'Max Pure Tool Latency':<25} | {base['max']:<15.2f} | {defd['max']:<15.2f} | {'-':<10}")
    print("="*75)

if __name__ == "__main__":
    print(">>> Initializing Daemon-Based Pure Performance Benchmark <<<")
    cleanup_containers()
    
    try:

        start_container("Baseline (Native Docker)", "baseline")
        base_res = run_tool_bench(CONTAINER_NAME_BASE, "Baseline")

        start_container("Defended Sandbox (AppArmor+Seccomp)", "defended")
        defd_res = run_tool_bench(CONTAINER_NAME_DEFD, "Defended")

        print_results(base_res, defd_res)

    finally:
        print("\n[+] Cleaning up test containers...")
        cleanup_containers()
