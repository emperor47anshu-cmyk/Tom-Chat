import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

class ConnectionManager:
    def __init__(self):
        self.rooms = {"general": [], "coding": [], "random": []}
        self.usernames = {}
        pass

    def is_username_taken(self, username: str) -> bool:
        # Loop over self.usernames.values() and return True if any existing_name.lower() == username.lower()
        for existing_name in self.usernames.values():
            if existing_name.lower() == username.lower():
                return True
        return False

    async def connect(self, websocket: WebSocket, username: str, room: str) -> bool:
        # 1. If not username.strip() or self.is_username_taken(username):
        stripped_name = username.strip()
        if not stripped_name or self.is_username_taken(stripped_name):
            await websocket.send_text(json.dumps({"type": "error" , "message": "username unavailable!!"}))
            return False
        #       await websocket.send_text(json.dumps({"type": "error", "message": "Username unavailable!"}))
        #       return False
        self.usernames[websocket] = stripped_name
        self.rooms[room].append(websocket)
        return True

    def disconnect(self, websocket: WebSocket, room: str):
        # 1. If room in self.rooms and websocket in self.rooms[room]:
        if room in self.rooms and websocket in self.rooms[room]:
            self.rooms[room].remove(websocket)
        return self.usernames.pop(websocket,None)
        #       self.rooms[room].remove(websocket)
        # 2. Return self.usernames.pop(websocket, None)
        pass

    async def broadcast(self, room: str, payload: dict):
        # Convert payload to string using json.dumps(payload)
        message = json.dumps(payload)
        # Loop through every client in self.rooms.get(room, []) and await client.send_text(...)
        for client in self.rooms.get(room,[]):
            await client.send_text(message)
        pass



app = FastAPI()
manager = ConnectionManager()
@app.get("/")
async def get_home():
    return FileResponse("index.html")

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    # Blank 1: How do we accept the incoming websocket connection?
    await websocket.accept()

    # Wait for the user's first message (e.g., '{"username": "Anshuman", "room": "general"}')
    raw_data = await websocket.receive_text()
    data = json.loads(raw_data)

    username = data["username"]
    room = data["room"]

    # Blank 2: Call manager.connect with websocket, username, and room
    connected = await manager.connect(websocket, username, room)
    if not connected:
        await websocket.close()
        return
    payload = {"type": "system" ,"message": f"{username} joined"}
    await manager.broadcast(room,payload)
    try:
        while True:
              raw_data = await websocket.receive_text()
              data = json.loads(raw_data)
              payload = {"type": "chat", "username": username, "text": data["text"]}
              await manager.broadcast(room,payload)
            

                

    except WebSocketDisconnect:
            manager.disconnect(websocket, room)
            payload ={"type": "system" ,"message": f"{username} left"}
            await manager.broadcast(room, payload)
            


    