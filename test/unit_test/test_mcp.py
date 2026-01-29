import asyncio
from config.mcp import FastMCPConfig

async def main():
    mcp = FastMCPConfig()

    tools = await mcp.list_tools()
    print("TOOLS:", tools)

    res = await mcp.call_tool("package", {"query": "hello"})
    print("RESULT:", res)

asyncio.run(main())
