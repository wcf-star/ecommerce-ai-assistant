from fastapi import APIRouter, WebSocket

router = APIRouter(prefix="/chat", tags=["chat"])


@router.websocket("/ws")
async def chat_ws(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json({"type": "connected", "message": "客服会话已连接"})
    while True:
        data = await websocket.receive_text()
        await websocket.send_json({"type": "token", "text": "当前为骨架模式，未连接模型网关。"})
        await websocket.send_json({"type": "done", "reply": data})
