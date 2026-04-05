import uuid
import chromadb
from chromadb.config import Settings
from typing import List, Dict

from config import settings

class VectorStore:
    def __init__(self):
        # Initialize chroma client
        self.client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIRECTORY)
        self.collection = self.client.get_or_create_collection(name=settings.COLLECTION_NAME)

    def add_documents(self, documents: List[str], embeddings: List[List[float]], metadatas: List[Dict[str, str]] = None):
        """
        Add documents and their embeddings to the vector store.
        """
        if not metadatas:
            metadatas = [{} for _ in range(len(documents))]
        
        ids = [str(uuid.uuid4()) for _ in range(len(documents))]
        
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )

    def search(self, query_embedding: List[float], n_results: int = 5) -> List[str]:
        """
        Search for documents logically close to the query embedding.
        Returns a list of the documents' text (contents).
        """
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        
        # results["documents"] is a list of lists of strings
        # E.g., [['doc1_content', 'doc2_content']]
        if results and "documents" in results and results["documents"]:
             return results["documents"][0]
        return []

vector_store = VectorStore()
