from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import logging

from config import settings
from services.youtube import extract_transcript
from services.chunking import chunk_text
from services.embeddings import get_embeddings, get_embedding
from services.vector_store import vector_store
from services.llm import generate_answer, generate_summary, generate_quiz

app = FastAPI(title="YouTube RAG API")

# Add CORS middleware to allow requests from the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.get("/")
def root():
    return {"message": "YT RAG Backend is running"}

class ProcessVideoRequest(BaseModel):
    url: str

class AskRequest(BaseModel):
    question: str

@app.post("/process-video")
def process_video(request: ProcessVideoRequest):
    """
    Endpoint to process a YouTube video URL.
    Extracts transcript, chunks it, generates embeddings, and saves to the vector DB.
    """
    try:
        url = request.url
        logger.info(f"Processing URL: {url}")
        
        # 1. Extract Transcript (captions first, then Whisper on audio if allowed)
        transcript_text, transcript_source = extract_transcript(url)
        if not transcript_text:
            raise HTTPException(status_code=400, detail="Could not extract transcript.")
        logger.info(
            "Extracted transcript of length: %s (source=%s)",
            len(transcript_text),
            transcript_source,
        )
        
        # 2. Chunking
        chunks = chunk_text(
            transcript_text,
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP
        )
        logger.info(f"Split transcript into {len(chunks)} chunks.")
        
        # 3. Embeddings
        # Since generating many embeddings can take time with Ollama locally,
        # we log progress.
        embeddings = get_embeddings(chunks)
        logger.info("Successfully generated embeddings for chunks.")
        
        # 4. Vector Storage
        # Add source URL as metadata for all chunks
        metadatas = [{"source": url} for _ in range(len(chunks))]
        vector_store.add_documents(chunks, embeddings, metadatas)
        logger.info("Successfully stored chunks in vector database.")
        
        return {
            "status": "success",
            "message": f"Successfully processed video and stored {len(chunks)} chunks in vector database.",
            "chunks_processed": len(chunks),
            "transcript_source": transcript_source,
        }
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.warning("Invalid input processing video: %s", e)
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error(f"Error processing video: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ask")
def ask_question(request: AskRequest):
    """
    Endpoint to ask a question based on indexed transcripts.
    Generates an embedding for the question, retrieves relevant chunks,
    and uses the LLM to generate an answer based only on those chunks.
    """
    try:
        question = request.question
        logger.info(f"Received question: {question}")
        
        # 1. Generate embedding for the question
        query_embedding = get_embedding(question)
        
        # 2. Retrieve relevant chunks from Vector DB
        relevant_chunks = vector_store.search(query_embedding, n_results=3)
        
        if not relevant_chunks:
            return {"answer": "I don't have enough context from the videos to answer this question."}
            
        # 3. Combine retrieved chunks into context string
        context = "\n\n---\n\n".join(relevant_chunks)
        logger.info(f"Retrieved {len(relevant_chunks)} contexts.")
        
        # 4. Generate Answer using LLM
        answer = generate_answer(context, question)
        
        return {
            "status": "success",
            "question": question,
            "answer": answer,
            "context_used": relevant_chunks
        }
        
    except Exception as e:
        logger.error(f"Error answering question: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/summary")
def summarize_video():
    """
    Endpoint to trigger a full-video summary based on all transcript chunks.
    Since combining all chunks might exceed the context window, it gathers the most relevant
    content by querying common topics, or simply concatenates up to a limit.
    """
    try:
        logger.info("Generating summary...")
        
        # We query the vector store generically to fetch the top 10 diverse chunks.
        # An alternative is extracting the full transcript fresh.
        # But this works using the indexed data.
        query_embedding = get_embedding("Summary of main points, core ideas, and key concepts of the entire video.")
        relevant_chunks = vector_store.search(query_embedding, n_results=10)
        
        if not relevant_chunks:
             return {"summary": "Please process a video first so I can summarize it."}
             
        context = "\n\n---\n\n".join(relevant_chunks)
        summary = generate_summary(context)
        
        return {
            "status": "success",
            "summary": summary
        }
        
    except Exception as e:
        logger.error(f"Error generating summary: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/quiz")
def create_quiz():
    """
    Endpoint to generate a 5-10 question quiz based on the video transcript.
    """
    try:
        logger.info("Generating quiz...")
        
        # Fetch diverse chunks to generate questions from
        query_embedding = get_embedding("Important facts, details, and quiz-worthy concepts from the video.")
        relevant_chunks = vector_store.search(query_embedding, n_results=10)
        
        if not relevant_chunks:
             return {"quiz": "Please process a video first so I can generate a quiz."}
             
        context = "\n\n---\n\n".join(relevant_chunks)
        quiz = generate_quiz(context)
        
        return {
            "status": "success",
            "quiz": quiz
        }
        
    except Exception as e:
        logger.error(f"Error generating quiz: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
