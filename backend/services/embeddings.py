import requests
from typing import List

from config import settings

def get_embedding(text: str) -> List[float]:
    """
    Generates an embedding for a specific text string using Ollama.
    """
    url = f"{settings.OLLAMA_HOST}/api/embeddings"
    data = {"prompt": text, "model": settings.EMBEDDING_MODEL}
    
    response = requests.post(url, json=data)
    response.raise_for_status()
    
    response_json = response.json()
    if 'embedding' not in response_json:
        raise ValueError("No embedding returned from API.")
    
    return response_json['embedding']

def get_embeddings(texts: List[str]) -> List[List[float]]:
    """
    Generates embeddings for a list of text strings by calling the Ollama
    API sequentially.
    """
    # Note: Ollama's /api/embeddings expects a single prompt.
    # Therefore, we call get_embedding for each text chunk.
    embeddings = []
    for text in texts:
        embeddings.append(get_embedding(text))
        
    return embeddings
