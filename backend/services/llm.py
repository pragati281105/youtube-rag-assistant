import requests
from config import settings

def generate_answer(context: str, question: str) -> str:
    """
    Given the retrieved context and user's question, generates
    an answer based ONLY on the context.
    """
    
    prompt = f"""Use the following pieces of retrieved context from a video transcript to answer the question.
If you don't know the answer based on the context, just say that you don't know, don't try to make up an answer.

Context:
{context}

Question:
{question}

Answer:"""
    
    url = f"{settings.OLLAMA_HOST}/api/generate"
    data = {
        "model": settings.LLM_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
             "temperature": 0.1
        }
    }
    
    response = requests.post(url, json=data)
    response.raise_for_status()
    
    response_json = response.json()
    if 'response' not in response_json:
        raise ValueError("No response returned from API.")
        
    return response_json['response']

def generate_summary(context: str) -> str:
    """
    Given the full or partial transcript context, generates a concise summary.
    """
    prompt = f"""Summarize the following video transcript. Make it concise and highlight the main points.

Transcript:
{context}

Summary:"""
    
    url = f"{settings.OLLAMA_HOST}/api/generate"
    data = {
        "model": settings.LLM_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
             "temperature": 0.3
        }
    }
    
    response = requests.post(url, json=data)
    response.raise_for_status()
    
    response_json = response.json()
    if 'response' not in response_json:
        raise ValueError("No response returned from API.")
        
    return response_json['response']

def generate_quiz(context: str) -> str:
    """
    Given the full or partial transcript context, generates 5-10 quiz questions.
    """
    prompt = f"""Based on the following video transcript, generate 5-10 quiz questions with their answers.
Format the output clearly with Question # and Answer #.

Transcript:
{context}

Quiz:"""
    
    url = f"{settings.OLLAMA_HOST}/api/generate"
    data = {
        "model": settings.LLM_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
             "temperature": 0.3
        }
    }
    
    response = requests.post(url, json=data)
    response.raise_for_status()
    
    response_json = response.json()
    if 'response' not in response_json:
        raise ValueError("No response returned from API.")
        
    return response_json['response']

