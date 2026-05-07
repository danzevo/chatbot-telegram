import asyncio
from openai import AsyncOpenAI
from core.config import LM_STUDIO_BASE_URL, LLM_MODEL_NAME 
from services import telegram_api

# Initialize the client pointing to LM Studio
client = AsyncOpenAI(base_url=LM_STUDIO_BASE_URL, api_key="lm-studio")

async def _keep_typing(chat_id: int, stop_event: asyncio.Event):
    """
    Continuously sends the 'typing...' action every 4 seconds
    until stop_event is set (i.e., the LLM finishes).
    Telegram's typing indicator expires after 5 seconds,
    so we re-send it every 4s to keep it alive.
    """
    while not stop_event.is_set():
        try:
            await telegram_api.send_typing_action(chat_id)
        except Exception as e:
            # Log the error so we can see WHY typing is not showing
            print(f"[typing] Failed to send typing action: {e}")
            break # Stop the loop if we can't reach Telegram

        try:
            # Wait 4 seconds OR until the stop event fires, whichever comes first
            await asyncio.wait_for(stop_event.wait(), timeout=4.0)
        except asyncio.TimeoutError:
            pass # Timeout is expected, just loop and re-send typing

async def process_and_reply(chat_id: int, user_message: str):
    """Orchestrates asking the LLM and sending the result to Telegram."""
    # Show typing indicator
    # await telegram_api.send_typing_action(chat_id)
    stop_typing = asyncio.Event()

    # Start the typing loop in the background
    typing_task = asyncio.create_task(_keep_typing(chat_id, stop_typing))

    try:
        # Generate response from Llama 3
        response = await client.chat.completions.create(
            model=LLM_MODEL_NAME,
            messages=[
                {"role": "system",
                "content": "You are a helpful Telegram AI assistent."},
                {"role": "user",
                "content": user_message}
            ],
            temperature=0.7,
            max_tokens=500
        )

        reply_text = response.choices[0].message.content
    except Exception as e:
        print(f"LLM Error: {e}")
        reply_text = "Sorry, my local AI server (LM Studio) is not responding."
    finally:
         # Always stop the typing loop, whether LLM succeeded or failed
         stop_typing.set()
         await typing_task # Wait for the typing task to cleanly exit

    # Send the final text back to the user
    await telegram_api.send_message(chat_id, reply_text)
