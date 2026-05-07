from fastapi import FastAPI
from routers import webhook

app = FastAPI(title="Local Llama Telegram Bot")

# Include the webhook routes
app.include_router(webhook.router)

@app.get("/")
async def root():
    return {"message": "Telegram Bot Server is running!"}

# Run with: uvicorn main:app --reload