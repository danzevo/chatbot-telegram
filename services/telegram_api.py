import httpx
from core.config import TELEGRAM_API_URL, SSL_VERIFY

async def send_message(chat_id: int, text: str):
    """Sends a text message to a specific Telegram chat."""
    async with httpx.AsyncClient(verify=SSL_VERIFY) as client:
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "Markdown"
        }

        await client.post(f"{TELEGRAM_API_URL}/sendMessage", json=payload)

async def send_typing_action(chat_id: int):
    """Shows the 'Bot is typing...' indicator in Telegram."""
    async with httpx.AsyncClient(verify=SSL_VERIFY) as client:
        await client.post(f"{TELEGRAM_API_URL}/sendChatAction",
                        json={"chat_id": chat_id, "action": "typing"})