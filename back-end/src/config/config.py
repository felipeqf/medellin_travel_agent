from pydantic_settings import BaseSettings

class Config(BaseSettings):
    EMBEDDINGS_MODEL_NAME: str = "models/gemini-embedding-001"
    LLM_MODEL_NAME: str = "gemini-2.5-flash"
    GOOGLE_API_KEY: str = ""
    GOOGLE_MAPS_API_KEY: str = ""
    CHUNK_SIZE: int = 2000
    CHUNK_OVERLAP: int = 200
    WEAVIATE_URL: str = ""
    WEAVIATE_API_KEY: str = ""
    GRAPHHOPPER_API_KEY: str = ""
    OPENWEATHER_API_KEY: str = ""
    SPOTIFY_CLIENT_ID: str = ""
    SPOTIFY_CLIENT_SECRET: str = ""
    MCP_SERVER_URL: str = "http://localhost:8080/sse"
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_HOST: str = "https://us.cloud.langfuse.com" 
    LANGFUSE_ENABLED: bool = True

    model_config = {
        "env_file": ".env",
        "extra": "allow",
    }
