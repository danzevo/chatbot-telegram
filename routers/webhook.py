from fastapi import APIRouter, Request, BackgroundTasks
from services.llm_service import process_and_reply

router = APIRouter()

@router.post("/webhook")
async def telegram_webhook(request: Request, background_tasks: BackgroundTasks):
    update = await request.json()

    # Check if the update is a standard text message
    if "message" in update and "text" in update["message"]:
        chat_id = update["message"]["chat"]["id"]
        user_text = update["message"]["text"]

        # Fire and forget: process in background, respond to Telegram immediately
        background_tasks.add_task(process_and_reply, chat_id, user_text)

    return {"status": "ok"}