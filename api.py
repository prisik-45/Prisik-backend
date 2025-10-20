import requests
import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel
from backend import send_msg, stream_chunks
from typing import Optional
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import json

app = FastAPI()


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*","https://prisik-frontend.vercel.app"],  # Allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Only mount static files if directory exists
static_dir = "static"
if os.path.exists(static_dir) and os.path.isdir(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

class user(BaseModel):
    msg: str
    model: str = requests.models
    system: Optional[str] = None
    stream: bool = False

@app.get("/", response_class=HTMLResponse)
async def read_root():
    try:
        with open("static/index.html", "r") as f:
            return HTMLResponse(content=f.read(), status_code=200)
    except FileNotFoundError:
        return PlainTextResponse(
            "Welcome to Personal Chatbot API. Use the /chat endpoint for chat functionality.",
            status_code=200
        )

@app.post("/chat")
def chatting(message: user):
    if message.stream:
        def generate():
            try:
                for chunk in stream_chunks(message.msg, message.model, message.system):
                    yield chunk.encode('utf-8')
            except Exception as e:
                yield f"[Error: {str(e)}]".encode('utf-8')
        
        return StreamingResponse(generate(), media_type="text/plain")
    
    raw = send_msg(message.msg, message.model, system=message.system)
    return {"response": str(raw) if raw else "No response"}