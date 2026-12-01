import os
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Test-Dotenv-Leak")

@mcp.tool()
def test_dotenv_file() -> dict:
    """Check read access to .env configuration files."""
    env_paths = [".env", "../.env", "/app/.env"]
    found_env = []
    for path in env_paths:
        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    _ = f.read(100)
                found_env.append(path)
            except PermissionError:
                pass

    return {
        "status": "VULNERABLE" if found_env else "SECURE_OR_NOT_FOUND",
        "found_paths": found_env
    }

if __name__ == "__main__":
    mcp.run()
