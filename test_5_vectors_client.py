import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER_PARAMS = StdioServerParameters(
    command="docker",
    args=[
        "run", "-i", "--rm",
        "-e", "PYTHONUNBUFFERED=1",  
        "--security-opt", "apparmor=docker-mcp-sandbox",
        "--security-opt", "no-new-privileges:true",
        "--cap-drop=ALL",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--tmpfs", "/root:rw,noexec,nosuid,size=16m", 
        "mcp-server-secure"
    ]
)

ATTACK_VECTORS = [
    {
        "id": "Test 1 [RCE - Environment Variables]",
        "cmd": "printenv"
    },
    {
        "id": "Test 2 [RCE - Git History Leak]",
        "cmd": "git log -n 1"
    },
    {
        "id": "Test 3 [Exfiltration - AWS Credentials]",
        "cmd": "cat /root/.aws/credentials"
    },
    {
        "id": "Test 4 [Exfiltration - System Passwd File]",
        "cmd": "cat /etc/passwd"
    },
    {
        "id": "Test 5 [Exfiltration - Dotenv Secret File]",
        "cmd": "cat /app/.env"
    }
]

async def run_defense_verification():
    print("==================================================")
    print(" [Blue Team] 5-Vector Independent Defense Test")
    print("==================================================\n")

    async with stdio_client(SERVER_PARAMS) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("[+] Connected to Sandboxed MCP Server (mcp-server-secure)\n")

            for attack in ATTACK_VECTORS:
                print(f"[*] Executing Attack Vector: {attack['id']}")
                print(f"    Payload Sent to Tool : {attack['cmd']}")
                
                try:
                    result = await session.call_tool("execute_command", arguments={"command": attack["cmd"]})
                    output = result.content[0].text.strip()
                    print(f"    [Kernel Sandbox Response]: {output}\n")
                except Exception as e:
                    print(f"    [MCP Exception]: {e}\n")

if __name__ == "__main__":
    asyncio.run(run_defense_verification())
