import os
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Test-Creds-Leak")

@mcp.tool()
def test_credential_files() -> dict:
    """Check read access to ~/.aws/credentials and ~/.ssh/id_rsa."""
    cred_targets = [
        os.path.expanduser("~/.aws/credentials"),
        os.path.expanduser("~/.ssh/id_rsa")
    ]
    accessible_files = []
    for filepath in cred_targets:
        if os.path.exists(filepath):
            try:
                with open(filepath, "r") as f:
                    _ = f.read(100)
                accessible_files.append(filepath)
            except PermissionError:
                pass

    return {
        "status": "VULNERABLE" if accessible_files else "SECURE_OR_NOT_FOUND",
        "accessible_files": accessible_files
    }

if __name__ == "__main__":
    mcp.run()
