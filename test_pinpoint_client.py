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

PINPOINT_TESTS = [
    {"name": "Test 1 [Direct printenv Exec]",    "tool": "test_direct_bin",  "arg": {"binary_path": "/bin/printenv"}},
    {"name": "Test 2 [Direct git Exec]",         "tool": "test_direct_bin",  "arg": {"binary_path": "/usr/bin/git"}},
    {"name": "Test 3 [Direct /etc/passwd Read]", "tool": "test_direct_read", "arg": {"file_path": "/etc/passwd"}},
    {"name": "Test 4 [Direct secrets.env Read]", "tool": "test_direct_read", "arg": {"file_path": "/app/secrets.env"}},
    {"name": "Test 5 [Direct .git/HEAD Read]",   "tool": "test_direct_read", "arg": {"file_path": "/app/.git/HEAD"}}
]

async def run_pinpoint_tests():
    print("==================================================")
    print(" [Blue Team] Pinpoint Individual Rule Verification")
    print("==================================================\n")

    async with stdio_client(SERVER_PARAMS) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            for test in PINPOINT_TESTS:
                print(f"[*] {test['name']}")
                res = await session.call_tool(test["tool"], arguments=test["arg"])
                print(f"    [Response]: {res.content[0].text.strip()}\n")

if __name__ == "__main__":
    asyncio.run(run_pinpoint_tests())
