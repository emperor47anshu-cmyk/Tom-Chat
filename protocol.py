import struct

VERSION = 1
HEADER_FORMAT =">BBH"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
MSG_JOIN = 1
MSG_CHAT= 2
MSG_ERROR = 3
MSG_LEAVE = 4

def pack(msg_type: int ,  payload: str) -> bytes:
    payload_bytes = payload.encode("utf-8")
    header = struct.pack(HEADER_FORMAT, VERSION, msg_type, len(payload_bytes))
    return header +payload_bytes   
    
def unpack(data: bytes) -> tuple[int, str]:
    if len(data) < HEADER_SIZE:
        raise ValueError("invalid")
    version, msg_type, payload_len=struct.unpack(HEADER_FORMAT,data[:HEADER_SIZE]) 
    if version != VERSION:
        raise ValueError("Invalid 2")
    payload_bytes = data[HEADER_SIZE:]
    if len(payload_bytes) != payload_len:
              raise ValueError("Invalid 3")
    payload = payload_bytes.decode("utf-8")
    return msg_type, payload