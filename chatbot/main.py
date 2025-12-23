import os
import uuid
import json
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv

from fastapi import FastAPI, WebSocket, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from rag_engine import rag_engine

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="Physical AI & Humanoid Robotics Chatbot")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create history directory
HISTORY_DIR = "history"
os.makedirs(HISTORY_DIR, exist_ok=True)

# Pydantic models
class ChatMessage(BaseModel):
    role: str
    content: str
    timestamp: datetime = datetime.now()

class ChatSession(BaseModel):
    session_id: str
    messages: List[ChatMessage] = []
    created_at: datetime = datetime.now()

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    message: str
    session_id: str

# In-memory storage for active sessions
active_sessions: Dict[str, ChatSession] = {}

def save_session_history(session: ChatSession):
    """Save session history to file"""
    filename = f"{HISTORY_DIR}/{session.session_id}.json"
    with open(filename, "w") as f:
        json.dump(session.dict(), f, default=str)

def load_session_history(session_id: str) -> Optional[ChatSession]:
    """Load session history from file"""
    filename = f"{HISTORY_DIR}/{session_id}.json"
    if os.path.exists(filename):
        with open(filename, "r") as f:
            data = json.load(f)
            # Convert timestamps back to datetime objects
            messages = [
                ChatMessage(
                    role=msg["role"],
                    content=msg["content"],
                    timestamp=datetime.fromisoformat(msg["timestamp"])
                )
                for msg in data["messages"]
            ]
            return ChatSession(
                session_id=data["session_id"],
                messages=messages,
                created_at=datetime.fromisoformat(data["created_at"])
            )
    return None

@app.get("/")
async def root():
    return {"message": "Physical AI & Humanoid Robotics Chatbot API"}

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    # Create or retrieve session
    if request.session_id:
        session = active_sessions.get(request.session_id) or load_session_history(request.session_id)
        if not session:
            session = ChatSession(session_id=request.session_id)
    else:
        session_id = str(uuid.uuid4())
        session = ChatSession(session_id=session_id)
    
    # Add user message to session
    user_message = ChatMessage(role="user", content=request.message)
    session.messages.append(user_message)
    
    # Implement RAG logic
    # Search for relevant documents
    search_results = rag_engine.search(request.message)
                    
    # Combine search results into context
    context = "\n\n".join([result[0] for result in search_results])
                    
    # Generate response using RAG
    response_content = rag_engine.generate_response(request.message, context)
    
    # Add assistant response to session
    assistant_message = ChatMessage(role="assistant", content=response_content)
    session.messages.append(assistant_message)
    
    # Store session in active sessions
    active_sessions[session.session_id] = session
    
    # Save session history
    save_session_history(session)
    
    return ChatResponse(message=response_content, session_id=session.session_id)

@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    session = active_sessions.get(session_id) or load_session_history(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    if session_id in active_sessions:
        del active_sessions[session_id]
    
    filename = f"{HISTORY_DIR}/{session_id}.json"
    if os.path.exists(filename):
        os.remove(filename)
    
    return {"message": "Session deleted"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    session_id = None
    
    try:
        while True:
            data = await websocket.receive_text()
            
            # Parse the incoming message
            try:
                message_data = json.loads(data)
                user_message = message_data.get("message", "")
                
                if not session_id:
                    session_id = message_data.get("session_id") or str(uuid.uuid4())
                
                # Create or retrieve session
                if session_id:
                    session = active_sessions.get(session_id) or load_session_history(session_id)
                    if not session:
                        session = ChatSession(session_id=session_id)
                else:
                    session_id = str(uuid.uuid4())
                    session = ChatSession(session_id=session_id)
                
                # Add user message to session
                user_msg = ChatMessage(role="user", content=user_message)
                session.messages.append(user_msg)
                
                # Implement RAG logic
                # Search for relevant documents
                search_results = rag_engine.search(user_message)
                
                # Combine search results into context
                context = "\n\n".join([result[0] for result in search_results])
                
                # Generate response using RAG
                response_content = rag_engine.generate_response(user_message, context)
                
                # Add assistant response to session
                assistant_msg = ChatMessage(role="assistant", content=response_content)
                session.messages.append(assistant_msg)
                
                # Store session in active sessions
                active_sessions[session.session_id] = session
                
                # Save session history
                save_session_history(session)
                
                # Send response back
                response = {
                    "message": response_content,
                    "session_id": session_id
                }
                await websocket.send_text(json.dumps(response))
                
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({"error": "Invalid message format"}))
                
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        await websocket.close()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)