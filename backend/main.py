import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from backend.models.schemas import (
    MatchRequest,
    MatchResponse,
    ChatRequest,
    ChatResponse,
)
from backend.services.matching import load_scholarships, match_scholarships
from backend.services.chatbot import process_chat

load_dotenv()

app = FastAPI(
    title="Scholarship Finder API",
    description="HAI-Powered Transparent Scholarship & Exchange Finder Platform",
    version="1.0.0"
)

# Optional CORS middleware for flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    groq_key_configured = bool(
        os.getenv("GROQ_API_KEY") and 
        os.getenv("GROQ_API_KEY").strip() not in ("", "your_groq_api_key_here", "your_api_key")
    )
    dataset = load_scholarships()
    return {
        "status": "healthy",
        "groq_configured": groq_key_configured,
        "groq_model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        "total_scholarships": len(dataset),
        "dataset_loaded": len(dataset) > 0,
        "transparency_engine": "active"
    }


@app.get("/api/scholarships")
def get_scholarships():
    try:
        data = load_scholarships()
        return {"total": len(data), "scholarships": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load scholarship dataset: {str(e)}")


@app.post("/api/match", response_model=MatchResponse)
def match_opportunities(request: MatchRequest):
    try:
        response = match_scholarships(
            profile=request.profile,
            country_filter=request.country_filter,
            funding_filter=request.funding_filter,
            degree_filter=request.degree_filter,
            query=request.query
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Matching calculation failed: {str(e)}")


@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        response = await process_chat(request)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")


# Serve frontend static files
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
