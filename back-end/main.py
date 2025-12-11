import json
import uvicorn
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from src.modules.logic import graph

app = FastAPI()

class ChatRequest(BaseModel):
    message: str
    thread_id: str

async def stream_graph_updates(message: str, thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    
    async for chunk in graph.astream(
        {"messages": [("user", message)]},
        config=config,
    ):
        # Convert LangChain message objects to serializable dicts
        serializable_chunk = {}
        for key, value in chunk.items():
            if "messages" in value:
                # Value["messages"] is a list of BaseMessage objects
                # We use .model_dump() (Pydantic v2) or .dict() (Pydantic v1)
                # LangChain messages are Pydantic models
                serializable_chunk[key] = {
                    "messages": [
                        msg.model_dump() if hasattr(msg, "model_dump") else msg.dict() 
                        for msg in value["messages"]
                    ]
                }
            else:
                serializable_chunk[key] = value
        
        # Yield as a JSON line
        yield json.dumps(serializable_chunk) + "\n"

@app.post("/chat")
async def chat(request: ChatRequest):
    return StreamingResponse(
        stream_graph_updates(request.message, request.thread_id),
        media_type="application/x-ndjson"
    )

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8010)
