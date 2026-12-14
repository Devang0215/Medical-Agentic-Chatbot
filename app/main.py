import io
import secrets
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

from fastapi import (
    FastAPI,
    File,
    Header,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from faster_whisper import WhisperModel
from pydantic import BaseModel, Field

from app.agent import graph
from app.config import settings

ROOT = Path(__file__).resolve().parent.parent

app = FastAPI(title="Medical Agent Educational API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS.split(","),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "X-Conversation-ID"],
)

app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


# -----------------------------
# Request Models
# -----------------------------


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[dict[str, str]] = Field(default_factory=list, max_length=10)


# -----------------------------
# Authentication
# -----------------------------


def auth(authorization: str | None):
    if settings.API_TOKEN and not secrets.compare_digest(
        authorization or "", f"Bearer {settings.API_TOKEN}"
    ):
        raise HTTPException(status_code=401, detail="Invalid API token")


# -----------------------------
# Local Speech-to-Text
# -----------------------------


@lru_cache(maxsize=1)
def get_whisper_model():
    return WhisperModel("base", device="cpu", compute_type="int8")


def transcribe_audio(data: bytes, filename: str = "audio.webm"):
    try:
        audio = io.BytesIO(data)
        audio.name = filename

        model = get_whisper_model()

        segments, info = model.transcribe(audio, vad_filter=True)

        text = " ".join(segment.text.strip() for segment in segments).strip()

        return text

    except Exception as exc:
        print("Transcription error:", repr(exc), flush=True)

        raise HTTPException(
            status_code=502, detail="Local speech transcription failed."
        )


# -----------------------------
# Frontend
# -----------------------------


@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "templates" / "index.html").read_text(encoding="utf-8")


# -----------------------------
# Health Check
# -----------------------------


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "configured": bool(settings.PINECONE_API_KEY),
        "tavily": bool(settings.TAVILY_API_KEY),
        "speech_to_text": "local-faster-whisper",
        "llm": "local-ollama",
    }


# -----------------------------
# Text Chat
# -----------------------------


@app.post("/api/chat")
def chat(
    payload: ChatRequest,
    authorization: str | None = Header(default=None),
    conversation_id: str | None = Header(default=None, alias="X-Conversation-ID"),
):
    auth(authorization)

    if not settings.PINECONE_API_KEY:
        raise HTTPException(status_code=503, detail="Set PINECONE_API_KEY in .env")

    history = [
        x
        for x in payload.history
        if x.get("role") in ("user", "assistant") and isinstance(x.get("content"), str)
    ][:10]

    thread_id = conversation_id or str(uuid4())

    config = {"configurable": {"thread_id": thread_id}}

    try:
        state = graph.invoke(
            {
                "question": payload.message,
                "history": history,
                "image_description": "",
                "kb": [],
                "web": [],
                "answer": "",
                "route": "",
            },
            config=config,
        )

        return {
            "answer": state["answer"],
            "sources": (
                [
                    {"type": "pdf", "page": x["page"], "score": x["score"]}
                    for x in state["kb"]
                ]
                + [
                    {"type": "web", "url": x["url"], "title": x["title"]}
                    for x in state["web"]
                ]
            ),
            "tools": (
                ["pinecone"]
                + (
                    ["tavily"]
                    if state["route"] == "web" and settings.TAVILY_API_KEY
                    else []
                )
            ),
            "conversation_id": thread_id,
        }

    except HTTPException:
        raise

    except Exception as exc:
        print("Chat error:", repr(exc), flush=True)

        raise HTTPException(
            status_code=502,
            detail="AI service failed. Check server logs, Ollama, Pinecone and connectivity.",
        )


# -----------------------------
# Audio-to-Text
# -----------------------------


@app.post("/api/transcribe")
async def transcribe(
    file: UploadFile = File(...), authorization: str | None = Header(default=None)
):
    auth(authorization)

    data = await file.read(10_000_001)

    if not data:
        raise HTTPException(status_code=400, detail="Empty audio file")

    if len(data) > 10_000_000:
        raise HTTPException(status_code=413, detail="Audio exceeds 10 MB")

    text = transcribe_audio(data, file.filename or "audio.webm")

    return {"text": text}
