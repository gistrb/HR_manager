import json
import os
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from agents.graph import graph
from services.django_client import fetch_from_django

load_dotenv()

INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "change-me")
APP_HOST = os.getenv("APP_HOST", "127.0.0.1")
APP_PORT = int(os.getenv("APP_PORT", "8001"))

app = FastAPI(title="Attendance AI Backend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    employee_code: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str


class WhoamiResponse(BaseModel):
    employee_code: str
    name: str
    role: str
    department: str


@app.get("/")
async def root():
    return {"service": "attendance-backend", "status": "running"}


@app.get("/api/whoami/{employee_code}", response_model=WhoamiResponse)
async def whoami(employee_code: str):
    data = await fetch_from_django(f"employee/{employee_code}/")
    return WhoamiResponse(
        employee_code=data.get("employee_code", ""),
        name=f"{data.get('first_name', '')} {data.get('last_name', '')}".strip(),
        role=data.get("role", "employee"),
        department=data.get("department", ""),
    )


@app.post("/api/chat/stream")
async def chat_stream(payload: ChatRequest):
    user_message = payload.message
    if payload.employee_code:
        user_message = f"[employee_code: {payload.employee_code}] {payload.message}"

    initial_state = {
        "messages": [HumanMessage(content=user_message)],
        "next": "",
    }

    NODE_NAMES = {
        "Supervisor": "Supervisor analyzing request...",
        "ActionAgent": "ActionAgent processing...",
        "tools": "Calling tools...",
    }

    async def event_stream():
        async for event in graph.astream(initial_state, stream_mode="updates"):
            for node_name, node_output in event.items():
                status = NODE_NAMES.get(node_name, f"Processing: {node_name}")
                yield f"data: {json.dumps({'type': 'status', 'node': node_name, 'message': status})}\n\n"

                if "messages" in node_output:
                    msgs = node_output["messages"]
                    if msgs:
                        last = msgs[-1]
                        content = last.content if hasattr(last, "content") else str(last)
                        if content:
                            yield f"data: {json.dumps({'type': 'token', 'content': content})}\n\n"

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest):
    user_message = payload.message
    if payload.employee_code:
        user_message = f"[employee_code: {payload.employee_code}] {payload.message}"

    initial_state = {
        "messages": [HumanMessage(content=user_message)],
        "next": "",
    }

    result = await graph.ainvoke(initial_state)

    messages = result.get("messages", [])
    if not messages:
        return ChatResponse(reply="Sorry, I couldn't process that request.")

    last_message = messages[-1]
    content = last_message.content if hasattr(last_message, "content") else str(last_message)

    return ChatResponse(reply=content)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=APP_HOST, port=APP_PORT, reload=True)
