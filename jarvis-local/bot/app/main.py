import logging
import os
import json
import time
from typing import Optional

import httpx
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("jarvis-bot")


TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
ASSISTANT_BASE_URL = os.environ.get("ASSISTANT_BASE_URL", "http://assistant:8000")


def infer_task(text: str) -> Optional[str]:
    t = (text or "").lower()
    if any(m in t for m in ("```", "def ", "function", "class ", "import ", "git ", "docker ", "sql ", "json ")):
        return "code"
    if any(m in t for m in ("why ", "reason ", "step by step", "analyze ", "explain ")):
        return "reasoning"
    return None


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text("Jarvis está online. Envie uma mensagem.")


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat:
        return

    text = update.message.text or ""
    task = infer_task(text)
    conversation_id = str(update.effective_user.id) if update.effective_user else str(update.effective_chat.id)
    capability = None
    capability_args = None

    # Comandos simples para acionar capabilities (sem depender do modelo).
    if text.lower().startswith("/notes create"):
        capability = "notes.create"
        content = text[len("/notes create") :].strip()
        capability_args = {"content": content}
    elif text.lower().startswith("/notes list") or text.lower().strip() == "/notes":
        capability = "notes.list"
        capability_args = {}
    elif text.lower().startswith("/system info") or text.lower().strip() == "/system":
        capability = "system.info"
        capability_args = {}

    try:
        await context.bot.send_chat_action(update.effective_chat.id, ChatAction.TYPING)
        async with httpx.AsyncClient(timeout=180) as client:
            r = await client.post(
                f"{ASSISTANT_BASE_URL}/chat",
                json={
                    "message": text,
                    "task": task,
                    "conversation_id": conversation_id,
                    "capability": capability,
                    "capability_args": capability_args,
                },
            )
        r.raise_for_status()
        payload = r.json()
        response = payload.get("response")
        if response is None and "result" in payload:
            response = json.dumps(payload.get("result"), ensure_ascii=False, indent=2)
        response = response or ""
    except Exception as e:
        logger.exception("Failed to get assistant response")
        response = f"Erro ao chamar o assistant: {e}"

    await update.message.reply_text(response[:4000])


def main() -> None:
    if not TELEGRAM_TOKEN or TELEGRAM_TOKEN == "seu_token_aqui":
        logger.error("TELEGRAM_TOKEN não configurado. Bot ficará em modo idle até você atualizar o .env.")
        while True:
            time.sleep(60)

    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.run_polling()


if __name__ == "__main__":
    main()

