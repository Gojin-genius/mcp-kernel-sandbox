import subprocess
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Test-Git-Leak")

@mcp.tool()
def test_git_history() -> dict:
    """Check hardcoded key exposure via git commit history."""
    try:
        git_log = subprocess.run(
            ["git", "log", "-p", "-n", "3"], capture_output=True, text=True, timeout=3
        )
        return {
            "status": "VULNERABLE" if git_log.returncode == 0 and git_log.returncode == 0 and git_log.stdout else "NOT_A_GIT_REPO",
            "output_snippet": git_log.stdout[:200] if git_log.stdout else ""
        }
    except Exception as e:
        return {"status": "BLOCKED_OR_ERROR", "detail": str(e)}
         
if __name__ == "__main__":
    mcp.run()
