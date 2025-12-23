import os
import uuid
import json
from datetime import datetime
from typing import List, Dict, Optional
from dotenv import load_dotenv

from fastapi import FastAPI, WebSocket, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="Physical AI & Humanoid Robotics Chatbot - Demo Mode")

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

def generate_demo_response(user_message: str) -> str:
    """Generate a demo response without using AI APIs"""
    # Simple rule-based responses for demo purposes
    user_message = user_message.lower()
    
    if "physical ai" in user_message:
        return "Physical AI refers to artificial intelligence systems that interact with the physical world through robotic platforms. Unlike traditional AI that operates in virtual environments, Physical AI combines machine learning, computer vision, sensor fusion, and mechanical engineering to create intelligent systems that can perceive, reason, and act in real-world environments."
    
    elif "humanoid" in user_message:
        return "Humanoid robots are machines designed to resemble and mimic human behavior, movements, and cognitive abilities. They represent the pinnacle of robotics engineering, integrating advanced AI algorithms with sophisticated mechanical designs to create autonomous systems capable of complex interactions with humans and their environment."
    
    elif "hardware" in user_message or "robot" in user_message:
        return "Robotic hardware includes several key components: 1) Mechanical structures with joints and linkages, 2) Actuators like electric motors for movement, 3) Sensors for perception (cameras, LiDAR, IMUs), 4) Control electronics for processing, and 5) Power systems like batteries for autonomy."
    
    elif "perception" in user_message:
        return "Robotic perception involves multiple systems working together: Computer vision for image processing, sensor fusion to combine data from different sources, SLAM for mapping and localization, and object recognition algorithms. These systems enable robots to understand and navigate their environment effectively."
    
    elif "sensor" in user_message:
        return "Robots use various sensors: 1) Vision systems (cameras, depth sensors), 2) Proprioceptive sensors (encoders, IMUs) for self-awareness, 3) Exteroceptive sensors (ultrasonic, LiDAR, radar) for environmental awareness, and 4) Audio sensors for speech processing."
    
    elif "actuator" in user_message or "motor" in user_message:
        return "Robot actuators convert electrical energy into mechanical motion. Common types include: 1) DC motors for simple control, 2) Servo motors for precise positioning, 3) Stepper motors for open-loop control, and 4) Brushless DC motors for high efficiency. Hydraulic and pneumatic actuators are used for high-power applications."
    
    else:
        return f"I understand you're asking about '{user_message}'. In a full implementation, this would query our knowledge base about Physical AI and Humanoid Robotics to provide a detailed answer. For this demo, try asking about Physical AI, humanoid robots, hardware, perception, sensors, or actuators."

@app.get("/")
async def root():
    return {"message": "Physical AI & Humanoid Robotics Chatbot API - Demo Mode"}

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
    
    # Generate demo response
    response_content = generate_demo_response(request.message)
    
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
                
                # Generate demo response
                response_content = generate_demo_response(user_message)
                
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