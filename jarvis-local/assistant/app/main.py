import os
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://host.docker.internal:11434")
DEFAULT_MODEL = os.environ.get("DEFAULT_MODEL", "llama3.1:8b-instruct-q4_0")
CODE_MODEL = os.environ.get("CODE_MODEL", "deepseek-coder:6.7b-instruct")
REASONING_MODEL = os.environ.get("REASONING_MODEL", "qwen2.5:7b-instruct-q4_K_M")
SQLITE_PATH = os.environ.get("SQLITE_PATH", "/data/jarvis.sqlite")

SYSTEM_PROMPT = os.environ.get(
    "SYSTEM_PROMPT",
    "You are Jarvis, a privacy-first personal assistant. Be concise, accurate, and helpful.",
)

app = FastAPI(title="Jarvis Local Assistant", version="0.1.0")

from .memory import add_message, get_recent_messages, init_db
from .capabilities import execute_capability, get_capabilities


class ChatRequest(BaseModel):
    message: str
    task: Optional[str] = None  # general | code | reasoning
    conversation_id: str = "default"
    capability: Optional[str] = None  # notes.create | notes.list | system.info
    capability_args: Optional[dict] = None


def infer_task(text: str) -> str:
    t = (text or "").lower()
    code_markers = ("```", "def ", "function", "class ", "import ", "git ", "docker ", "sql ", "json ")
    reasoning_markers = ("why ", "reason ", "step by step", "analyze ", "explain ")

    if any(m in t for m in code_markers):
        return "code"
    if any(m in t for m in reasoning_markers):
        return "reasoning"
    return "general"


def select_model(task: Optional[str], message: str) -> str:
    if task:
        normalized = task.strip().lower()
        if normalized in ("code", "programming", "coding"):
            return CODE_MODEL
        if normalized in ("reasoning", "think", "analysis"):
            return REASONING_MODEL
        return DEFAULT_MODEL
    return {
        "code": CODE_MODEL,
        "reasoning": REASONING_MODEL,
        "general": DEFAULT_MODEL,
    }[infer_task(message)]


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/capabilities")
async def capabilities():
    caps = []
    for spec in get_capabilities():
        caps.append(
            {
                "name": spec.name,
                "description": spec.description,
                "schema": spec.schema,
            }
        )
    return {"capabilities": caps}


@app.post("/chat")
async def chat(req: ChatRequest):
    if req.capability:
        try:
            args = dict(req.capability_args or {})
            args.setdefault("conversation_id", req.conversation_id)
            result = execute_capability(SQLITE_PATH, req.capability, args)
            return {"capability": req.capability, "result": result}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

    model = select_model(req.task, req.message)
    history = get_recent_messages(SQLITE_PATH, req.conversation_id, limit=12)
    ollama_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    # Replay de histórico para dar memória persistente.
    for role, content in history:
        if role in ("user", "assistant"):
            ollama_messages.append({"role": role, "content": content})
    ollama_messages.append({"role": "user", "content": req.message})

    try:
        async with httpx.AsyncClient(timeout=180) as client:
            r = await client.post(
                f"{OLLAMA_URL}/api/chat",
                json={"model": model, "messages": ollama_messages, "stream": False},
            )
        r.raise_for_status()
        payload = r.json()
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"Ollama request failed: {e}") from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {e}") from e

    content = (payload.get("message") or {}).get("content", "").strip()
    if not content:
        # Keep behavior predictable for the bot; still return payload-less response.
        content = "Sorry, I couldn't generate a response."

    # Persistência: salva a mensagem do usuário e a resposta do assistant.
    add_message(SQLITE_PATH, req.conversation_id, "user", req.message)
    add_message(SQLITE_PATH, req.conversation_id, "assistant", content)

    return {"model": model, "response": content}


@app.on_event("startup")
def _startup():
    init_db(SQLITE_PATH)

