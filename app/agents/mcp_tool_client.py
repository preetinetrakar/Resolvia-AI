
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def get_mcp_server_parameters():
    """Configure the Resolvia AI MCP server."""

    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server.server"],
        cwd=str(PROJECT_ROOT)
    )


async def get_available_mcp_tools():
    """Discover tools exposed by the MCP server."""

    server_params = get_mcp_server_parameters()

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools_result = await session.list_tools()

            return [
                {
                    "name": tool.name,
                    "description": tool.description
                }
                for tool in tools_result.tools
            ]


async def call_mcp_tool(tool_name: str, arguments: dict):
    """Execute a registered MCP tool and return its result."""

    server_params = get_mcp_server_parameters()

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:

            await session.initialize()

            result = await session.call_tool(
                tool_name,
                arguments=arguments
            )

            # Display the actual MCP error.
            if result.isError:
                error_details = []

                for item in result.content:
                    if item.type == "text":
                        error_details.append(item.text)

                raise RuntimeError(
                    f"MCP tool failed: {tool_name}\n"
                    f"Details: {' '.join(error_details)}"
                )

            # Collect successful tool output.
            output = []

            for item in result.content:
                if item.type == "text":
                    output.append(item.text)

            return "\n".join(output)
