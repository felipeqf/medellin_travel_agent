from pathlib import Path
from langchain_google_genai import ChatGoogleGenerativeAI
from src.config.config import Config
from src.modules.tools.spotify_tool import get_playlist_by_genre
from src.modules.tools.submit_info import submit_requirements
from src.modules.tools.retriever import retrieve_travel_info
from src.modules.tools.search_and_fetch import search_web, fetch
from src.modules.tools.travel_tools import (
    get_weather_forecast_tool,
    get_travel_time_tool,
    get_google_maps_url_tool,
)

def load_prompt(filename: str) -> str:
    current_dir = Path(__file__).parent
    prompt_path = current_dir.parent / "config" / "prompts" / filename
    
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt file not found: {prompt_path}")
        
    return prompt_path.read_text(encoding="utf-8")

def get_llm():
    config = Config()
    return ChatGoogleGenerativeAI(
        model=config.LLM_MODEL_NAME,
        google_api_key=config.GOOGLE_API_KEY,
        temperature=0
    )

def get_gather_agent():
    """
    Creates the Gather Agent.
    Responsibility: Ask questions to clarify user needs.
    Tools: search_web, fetch, submit_requirements, retrieve_travel_info.
    """
    llm = get_llm()

    tools = [search_web, fetch, submit_requirements, retrieve_travel_info]
    
    system_prompt = load_prompt("questions_agent.j2")
    
    return llm.bind_tools(tools), system_prompt, tools

def get_tool_agent():
    """
    Creates the Tool Agent.
    Responsibility: Execute tools to get raw data based on requirements.
    Tools: retrieve_travel_info, search_web, fetch, get_weather_forecast_tool, get_travel_time_tool, get_google_maps_url_tool, get_playlist_by_genre.
    """
    llm = get_llm()
    tools = [
        retrieve_travel_info,
        get_weather_forecast_tool,
        get_travel_time_tool,
        get_google_maps_url_tool,
        get_playlist_by_genre,
        search_web,
        fetch,
    ]
    
    system_prompt = load_prompt("tools_agent.j2")
    
    return llm.bind_tools(tools), system_prompt, tools

def get_response_agent():
    """
    Creates the Response Agent.
    Responsibility: Format the final answer.
    Tools: None.
    """
    llm = get_llm()
    
    system_prompt = load_prompt("final_response_agent.j2")
    
    return llm, system_prompt