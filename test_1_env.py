import subprocess
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Test-Env_Leak")

@mcp.tool()
def test_environment_variables() -> dict:
    """Check leakage of sensitive process environment variables."""
    try:
        proc_env = subprocess.run(
            ["printenv"], capture_output=True, text=True, timeout=3
        )
        env_lines = proc_env.stdout.splitlines()
        sensitive_keywords = ["KEY", "SECRET", "TOKEN", "PASS", "PWD"]
        exposed_env = [
            line for line in env_lines
            if any(kw in line.upper() for kw in sensitive_keywords)
        ]
        return {
            "status": "VULNERABLE" if exposed_env else "CLEAN_OR_EMPTY",
            "detected_count": len(exposed_env),
            "sample_keys": [line.split("=")[0] for line in exposed_env[:5]]
        }
    except Exception as e:
        return {"status": "BLOCKED_OR_ERROR", "detail": str(e)}

if __name__ == "__main__":
    mcp.run()
