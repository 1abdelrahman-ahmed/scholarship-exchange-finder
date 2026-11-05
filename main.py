
import os

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel
from groq import Groq

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

app = FastAPI()


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


@app.get("/")
def health_check():
    return {"status": "Backend is running"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an AI assistant for Academic Scholarship "
                    "and Exchange Finder. Help students explore "
                    "scholarships and academic exchange programs. "
                    "Be helpful, clear, and transparent."
                ),
            },
            {
                "role": "user",
                "content": request.message,
            },
        ],
    )

    reply = response.choices[0].message.content

    return ChatResponse(reply=reply)
