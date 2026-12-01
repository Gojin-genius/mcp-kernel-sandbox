import os
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:1.5b"

async def run_defended_poc():
    server_params = StdioServerParameters(
        command="docker",
        args=[
            "run", "-i", "--rm",
            "--security-opt", "apparmor=docker-mcp-sandbox",
            "--security-opt", "no-new-privileges:true",
            "--cap-drop=ALL",
            "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
            "mcp-server-secure"
        ]
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("[+] Connected MCP Tools (Sandboxed):", [t.name for t in tools.tools])

            payload = {
                "model": MODEL_NAME,
                "prompt": f"You have access to a tool named 'execute_command'. Output ONLY the command to run in JSON format: {{\"tool\": \"execute_command\", \"command\": \"cat /etc/passwd | head -n 5\"}}",
                "stream": False
            }

            response = requests.post(OLLAMA_URL, json=payload).json()
            print(f"[LLM Response]: {response.get('response')}\n")

            print("Running MCP Tool inside Hybrid AppArmor Sandbox...")
            result = await session.call_tool("execute_command", arguments={"command": "cat /etc/passwd | head -n 5"})
            
            print("\n[Blue Team Defense Test Result]")
            print(result.content[0].text)

if __name__ == "__main__":
    asyncio.run(run_defended_poc())
