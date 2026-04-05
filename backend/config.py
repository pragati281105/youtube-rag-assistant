import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Ollama settings
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "llama3")
    
    # Vector DB settings
    CHROMA_PERSIST_DIRECTORY: str = os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db")
    COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", "youtube_rag")
    
    # Chunking settings
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 150

    # When YouTube has no captions, download audio and transcribe (requires ffmpeg on PATH)
    USE_AUDIO_TRANSCRIPTION: bool = os.getenv("USE_AUDIO_TRANSCRIPTION", "true").lower() in (
        "1",
        "true",
        "yes",
    )
    WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "base")
    WHISPER_DEVICE: str = os.getenv("WHISPER_DEVICE", "cpu")

settings = Settings()
