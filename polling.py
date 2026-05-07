import asyncio
import httpx
from core.config import TELEGRAM_API_URL, SSL_VERIFY
from services.llm_service import process_and_reply

async def poll_telegram():
    print(f"Starting bot in Polling mode... (SSL_VERIFY={SSL_VERIFY})")

    # 'offset' tells Telegram which messages we've already seen
    offset = 0
    timeout = 30 # We wait up to 30 seconds for Telegram to send a new message

    # We set the client timeout slightly higher than the polling timeout
    async with httpx.AsyncClient(timeout=timeout + 5, verify=SSL_VERIFY) as client:
        while True:
            try:
                # getUpdates asks Telegram for new messages
                response = await client.get(f"{TELEGRAM_API_URL}/getUpdates", 
                                            params={"offset": offset, "timeout": timeout})
                
                updates = response.json()

                if updates.get("ok") and updates.get("result"):
                    for update in updates["result"]:
                        # Update the offset so we don't process the same message twice
                        offset = update["update_id"] + 1

                        if "message" in update and "text" in update["message"]:
                            chat_id = update["message"]["chat"]["id"]

                            user_text = update["message"]["text"]

                            print(f"Received message from chat {chat_id}: {user_text}")

                        #Process the message in the background using your existing service
                        asyncio.create_task(process_and_reply(chat_id, user_text))
            except Exception as e:
                print(f"Network error (retrying in 5s): {e}")
                await asyncio.sleep(5)

if __name__ == "__main__":
    try:
        asyncio.run(poll_telegram())
    except KeyboardInterrupt:
        print("\nBot stopped.")