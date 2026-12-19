import json
import re

import protocol
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel

MAX_MESSAGE_LEN = 500

ROOM_NAME_PATTERN = re.compile(r"^[a-z0-9_-]{2,20}$")


class RoomCreate(BaseModel):
    name: str 
    created_by: str = "anon"


class connection_manager:
    def __init__(self):
        self.rooms = {"general": [], "coding": [], "random": []}
        self.usernames = {}


    def is_username_taken(self, username: str) -> bool:
        for existing_name in self.usernames.values():
            if existing_name.lower() == username.lower():
                return True
        return False

    async def connect(self, websocket: WebSocket, username: str, room: str) -> bool:
        stripped_name = username.strip()
        if not stripped_name or self.is_username_taken(stripped_name):
            error_packet = protocol.pack(protocol.MSG_ERROR,json.dumps({"type": "error", "message": "username is unavailable !!!"}) )
            
            await websocket.send_bytes(error_packet)
            return False

        self.usernames[websocket] = stripped_name
        self.rooms.setdefault(room, []).append(websocket)
        return True

    def disconnect(self, websocket: WebSocket, room: str):
        if room in self.rooms and websocket in self.rooms[room]:
            self.rooms[room].remove(websocket)
        
        return self.usernames.pop (websocket, None)


    async def broadcast(self, room: str, msg_type: int, payload: dict):
        packet = protocol.pack(msg_type, json.dumps(payload))
        dead = []

        for client in list(self.rooms.get(room, [])):
            try:
                await client.send_bytes(packet)
            
            
            except Exception:
                dead.append(client)
                

        for client in dead:
            self.disconnect(client, room)

    def room_users(self,room:str)->list[str]:
        return [self.usernames[ws] for ws in self.rooms.get(room,[])if ws in self.usernames]
    
                

app = FastAPI()
manager =  connection_manager()


@app.get("/")
async def get_home():
    return FileResponse("index.html")


@app.get("/rooms/page")
async def get_rooms_page():
    return FileResponse("rooms.html")


@app.get("/rooms")
async def get_rooms():
    return {"rooms": list(manager.rooms.keys())}


@app.post("/rooms", status_code=201)
async def create_room(body: RoomCreate):
    name = body.name.strip().lower()
    if not ROOM_NAME_PATTERN.match(name):
        raise  HTTPException(status_code=400, detail="Use 2-20 chars: a-z, 0-9, -, _")
    if name in manager.rooms:
        raise HTTPException(status_code=409, detail="Room already exists")
    manager.rooms[name] = []
    return {"name": name}

PROTECTED_ROOMS = {"general", "coding", "random"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    room = None
    username = None
    try:
        raw_data = await websocket.receive_bytes()
        msg_type, payload_str = protocol.unpack(raw_data)

        if msg_type != protocol.MSG_JOIN:
            await websocket.close()
            return

        data = json.loads(payload_str)
        
        username = str(data["username"]).strip()
        room = str(data["room"]).strip().lower()

        if not await manager.connect(websocket, username, room):
            await websocket.close()
            return
        await manager.broadcast(room,protocol.MSG_JOIN,{"type":"system","message":f"{username} Joined","users":manager.room_users(room),},)
        while True:
            raw_data = await websocket.receive_bytes()
            try:
                
                msg_type, payload_str = protocol.unpack(raw_data)
                text = str(json.loads(payload_str)["text"]).strip()
            except (ValueError, KeyError, TypeError):
                continue

            if msg_type != protocol.MSG_CHAT or not text:
                continue

            await manager.broadcast(
                room,
                protocol.MSG_CHAT,
                {"type": "chat", "username": username, "text": text[:MAX_MESSAGE_LEN]},
            )
            #closing time
    except WebSocketDisconnect:
       
        pass

    except (ValueError, KeyError, TypeError):
        try:
            await websocket.close()
        
        except Exception: 
            pass
    finally:
        if room :
            left_user = manager.disconnect(websocket,room)
            if left_user:
                await manager.broadcast(room,protocol.MSG_LEAVE,{"type":"system","message":f"{left_user} left","users":manager.room_users(room),},)
                
                
                
                
                
                
                
                
                
                
                
                
                
                
                
                
           
            
            
            
            
            
            
            
            
            
       