"""
步骤 2.2：用 Client 验证 MCP。
在项目根执行：python test_mcp_client.py
"""
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server/financial_mcp.py"],
    )
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("Financial MCP Server - 验证 Client")
            print("=" * 50)

            tools = await session.list_tools()
            print(f"工具数量: {len(tools.tools)}")
            for t in tools.tools:
                print(f"  - {t.name}: {t.description[:50]}...")
            print()

            print("调用 get_financials(symbol='600519')...")
            result = await session.call_tool("get_financials", arguments={"symbol": "600519"})
            text = result.content[0].text if result.content else str(result)
            print(f"  结果: {text}")
            print()

            print("调用 get_quote(symbol='600519')...")
            result = await session.call_tool("get_quote", arguments={"symbol": "600519"})
            text = result.content[0].text if result.content else str(result)
            print(f"  结果: {text}")
    print("验证结束。")


if __name__ == "__main__":
    asyncio.run(main())