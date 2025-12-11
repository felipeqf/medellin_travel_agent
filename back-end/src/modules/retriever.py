from src.config.config import Config
from src.config.logs import logger
import weaviate
import os
from langchain_weaviate import WeaviateVectorStore
from weaviate.classes.init import Auth
from langchain_google_genai import GoogleGenerativeAIEmbeddings


class Retriever:
    def __init__(self):
        self.config = Config()
        os.environ["GOOGLE_API_KEY"] = self.config.GOOGLE_API_KEY
        self.embeddings = GoogleGenerativeAIEmbeddings(model=self.config.EMBEDDINGS_MODEL_NAME)


    def retrieve_documents(self, question: str, k: int = 10):
        """Retrieve top-k documents from the vector store for a given question.

        This is a retrieval-only helper intended for use by agents/MCP tools.
        It returns raw, structured data instead of an LLM-formatted answer.

        Args:
            question: The query to search for.
            k: Number of documents to retrieve.

        Returns:
            A list of dicts with the retrieved documents and metadata.
        """
        with weaviate.connect_to_weaviate_cloud(
            cluster_url=self.config.WEAVIATE_URL,
            auth_credentials=Auth.api_key(self.config.WEAVIATE_API_KEY),
        ) as client:
            vectorstore = WeaviateVectorStore(
                client=client,
                index_name="Documents",
                text_key="content",
                embedding=self.embeddings,
            )

            try:
                # Use similarity_search_with_score so agents can see relevance scores
                docs_and_scores = vectorstore.similarity_search_with_score(
                    question,
                    k=k,
                )
            except Exception as e:
                logger.error(f"Error retrieving documents: {e}")
                return []

        results = []
        for doc, score in docs_and_scores:
            results.append(
                {
                    "content": getattr(doc, "page_content", ""),
                    "metadata": getattr(doc, "metadata", {}) or {},
                    "score": float(score),
                }
            )
        return results