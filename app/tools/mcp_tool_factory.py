import asyncio
from typing import Optional, List
from config.mcp import FastMCPConfig
from langchain_mcp_adapters.tools import convert_mcp_tool_to_langchain_tool

async def get_mcp_tool_by_name(
    mcp_server_key: Optional[str],
    tool_name: List[str]
):
    """
    Get single tool dari MCP server berdasarkan nama tool.
    
    Args:
        mcp_server_key: Key untuk MCP server (optional)
        tool_name: Nama tool yang dicari (contoh: ["faq"])
    
    Returns:
        Tool object dari MCP atau None jika tidak ditemukan
    """
    mcp_client = FastMCPConfig(server_key=mcp_server_key)
    tools = await mcp_client.list_tools()
    # Cari tool dengan nama yang sesuai
    tool_obj = [convert_mcp_tool_to_langchain_tool(mcp_client.client, t) for t in tools.tools if t.name in tool_name]
    return tool_obj

def make_mcp_tool_from_name(
    mcp_server_key: Optional[str],
    tool_name: List[str]
):
    """
    Binding tool dari MCP server berdasarkan nama tool saja.
    Otomatis mengambil description dan schema dari MCP tool.
    
    Args:
        mcp_server_key: Key untuk MCP server (optional)
        tool_name: Nama tool yang ingin di-bind (contoh: "faq")
    
    Returns:
        LangChain BaseTool yang sudah di-bind dengan MCP tool
    
    Example:
        faq_tool = make_mcp_tool_from_name(mcp_server_key="ai-search", tool_name="faq")
        qna_agent = QNAAgent(llm=llm, tools=[faq_tool])
    """
    # Get tool dari MCP server
    tool_obj = asyncio.run(get_mcp_tool_by_name(mcp_server_key, tool_name))
    
    return tool_obj