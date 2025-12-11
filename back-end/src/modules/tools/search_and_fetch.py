from langchain_core.tools import tool
from src.utils.mcp_client import mcp_client

@tool
async def search_web(queries: list[str]) -> str:
    """
    Search the web for information about a topic.
    Use this tool when you need to find current information, reviews, or details not present in your documents.
    Args:
        queries: A list of search queries to execute.
    """
    try:
        session = await mcp_client.get_session()
        # The tool name "search" comes from test.py output
        result = await session.call_tool("search", arguments={"queries": queries})
        
        # Result content is a list of TextContent or ImageContent. 
        # We join all text content.
        text_content = []
        for content in result.content:
            if hasattr(content, "text"):
                text_content.append(content.text)
        
        return "\n\n".join(text_content)
    except Exception as e:
        return f"Error performing search: {str(e)}"

@tool
async def fetch(urls: list[str]) -> str:
    """
    Fetch the content of specific URLs.
    Use this tool when you have a URL and need to read its content.
    Args:
        urls: A list of URLs to fetch.
    """
    try:
        session = await mcp_client.get_session()
        result = await session.call_tool("fetch", arguments={"urls": urls})
        
        text_content = []
        for content in result.content:
            if hasattr(content, "text"):
                text_content.append(content.text)
                
        return "\n\n".join(text_content)
    except Exception as e:
        return f"Error fetching URLs: {str(e)}"

