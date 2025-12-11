"""
Langfuse client singleton for the multi-agent travel app.
"""
from langfuse import Langfuse
from src.config.config import Config

_langfuse_client = None

def get_langfuse_client():
    """Get or create Langfuse client singleton"""
    global _langfuse_client
    if _langfuse_client is None:
        config = Config()
        if config.LANGFUSE_ENABLED and config.LANGFUSE_PUBLIC_KEY and config.LANGFUSE_SECRET_KEY:
            try:
                _langfuse_client = Langfuse(
                    public_key=config.LANGFUSE_PUBLIC_KEY,
                    secret_key=config.LANGFUSE_SECRET_KEY,
                    host=config.LANGFUSE_HOST
                )
                print("✅ Langfuse v3 initialized successfully")
            except Exception as e:
                print(f"⚠️ Failed to initialize Langfuse: {e}")
    return _langfuse_client

def is_langfuse_configured():
    """Check if Langfuse is properly configured"""
    config = Config()
    return bool(
        config.LANGFUSE_ENABLED and 
        config.LANGFUSE_PUBLIC_KEY and 
        config.LANGFUSE_SECRET_KEY
    )

def create_observation(name: str, observation_type: str = "span", **kwargs):
    """Helper to create observations"""
    if not is_langfuse_configured() or not _langfuse_client:
        return None
    
    try:
        return _langfuse_client.start_as_current_observation(
            as_type=observation_type,
            name=name,
            **kwargs
        )
    except Exception as e:
        print(f"⚠️ Failed to create observation {name}: {e}")
        return None

# Initialize on module load
langfuse_client = get_langfuse_client()