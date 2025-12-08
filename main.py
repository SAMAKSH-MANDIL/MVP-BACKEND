# main.py
import logging  # <-- added
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from client import run_chat   # <-- IMPORTANT: async version import karo
import uvicorn

# configure logging (terminal verbose)
logging.basicConfig(
    level=logging.DEBUG,  # show everything
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI()

# Allow frontend
origins = [
    "http://localhost:3000",
    "http://localhost:5173",  # Vite
    "http://127.0.0.1:5173",
    "http://localhost:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    thread_id: str

class ChatResponse(BaseModel):
    reply: str

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    logger.info(f"API /chat called: thread={req.thread_id}, message={req.message}")  # <-- added
    reply = await run_chat(req.message, req.thread_id)
    logger.info(f"Response from chatbot: {reply}")  # <-- added
    return ChatResponse(reply=reply)

if __name__ == "__main__":
    logger.info("Starting FastAPI server with Uvicorn...")  # <-- added
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )