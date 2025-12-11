from langchain_core.tools import tool
from src.modules.retriever import Retriever
from typing import Any

@tool
def retrieve_travel_info(query: str) -> str:
    """Retrieve travel information, including places to visit, restaurants, and tips for Medellin."""
    retriever = Retriever()
    results = retriever.retrieve_documents(query)
    
    formatted_results = []
    for i, doc in enumerate[Any](results, 1):
        content = doc.get("content", "")
        score = doc.get("score", 0.0)
        formatted_results.append(
            f"Document {i} (Score: {score:.4f}):\nContent: {content}\n{'-'*20}"
        )
    return "\n".join(formatted_results) if formatted_results else "No relevant information found."