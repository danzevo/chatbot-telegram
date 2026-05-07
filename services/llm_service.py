from openai import AsyncOpenAI
from core.config import LM_STUDIO_BASE_URL, LLM_MODEL_NAME 
from services import telegram_api

# Initialize the client pointing to LM Studio
client = AsyncOpenAI(base_url=LM_STUDIO_BASE_URL, api_key="lm-studio")

async def process_and_reply(chat_id: int, user_message: str):
    """Orchestrates asking the LLM and sending the result to Telegram."""
    try:
        # Show typing indicator
        await telegram_api.send_typing_action(chat_id)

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

    # Send the final text back to the user
    await telegram_api.send_message(chat_id, reply_text)
