import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

from .data_loader import load_all_documents
from .vectorstore import FaissVectorStore

load_dotenv()


class RAGSearch:
    """Retrieves the most relevant chunks for a query, then asks Claude to summarize them"""

    def __init__(self, persist_dir: str = "faiss_store", data_dir: str = "data",
                 embedding_model: str = "all-MiniLM-L6-v2", llm_model: str = "claude-sonnet-4-5-20250929"):
        self.vectorstore = FaissVectorStore(persist_dir, embedding_model)

        faiss_path = os.path.join(persist_dir, "faiss.index")
        meta_path = os.path.join(persist_dir, "metadata.pkl")
        if not os.path.exists(faiss_path) or not os.path.exists(meta_path):
            docs = load_all_documents(data_dir)
            self.vectorstore.build_from_documents(docs)
        else:
            self.vectorstore.load()

        self.llm = ChatAnthropic(model=llm_model)
        print(f"[INFO] Claude LLM initialized: {llm_model}")

    def search_and_summarize(self, query: str, top_k: int = 5) -> str:
        results = self.vectorstore.search(query, top_k=top_k)
        texts = [r["metadata"].get("text", "") for r in results if r["metadata"]]
        context = "\n\n".join(texts)
        if not context:
            return "No relevant documents found"
        prompt = f"Summarize the following context for the query: '{query}'\n\nContext:\n{context}"
        response = self.llm.invoke(prompt)
        return response.content
