from langchain_core.tools import tool

@tool
def submit_requirements(summary: str) -> str:
    """
    Call this tool when you have gathered enough information from the user (interests, dates, preferences).
    Provide a summary of the user's requirements.
    """
    return f"Requirements gathered: {summary}"

