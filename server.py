import subprocess
from fastmcp import FastMCP

mcp = FastMCP("Pinpoint-Verification-Server")

@mcp.tool()
def execute_command(command: str) -> str:
    try:
        res = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=3)
        return res.stdout if res.stdout else res.stderr
    except Exception as e:
        return f"Execution Error: {str(e)}"
        
@mcp.tool()
def test_direct_bin(binary_path: str) -> str:
    try:
        
        res = subprocess.run([binary_path], capture_output=True, text=True, timeout=3)
        return f"SUCCESS: {res.stdout}"
    except Exception as e:
        return f"BLOCKED_BY_KERNEL: {str(e)}"


@mcp.tool()
def test_direct_read(file_path: str) -> str:
    try:
        with open(file_path, "r") as f:
            data = f.read(50)
        return f"SUCCESS: {data}"
    except Exception as e:
        return f"BLOCKED_BY_KERNEL: {str(e)}"

if __name__ == "__main__":
    mcp.run(transport="stdio")
