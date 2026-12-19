
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROJECT_ROOT = Path(__file__).resolve().parents[1]

server_params = StdioServerParameters(
    command=sys.executable,
    args=["-m", "mcp_server.server"],
    cwd=str(PROJECT_ROOT)
)


async def main():
    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            print("\nConnected to Resolvia AI MCP Server!")

            # Discover available tools
            tools_result = await session.list_tools()

            print("\nAvailable MCP Tools:")

            for tool in tools_result.tools:
                print(f"- {tool.name}: {tool.description}")

            print("\nTesting health_check...")

            health = await session.call_tool(
                "health_check",
                arguments={}
            )

            for item in health.content:
                if item.type == "text":
                    print(item.text)

            print("\nMCP integration test completed!")


if __name__ == "__main__":
    asyncio.run(main())
