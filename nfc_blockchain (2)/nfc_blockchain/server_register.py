from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from database import DatabaseManager
import threading
import asyncio
import websockets
from acr122u_reader import ACR122UReader

app = Flask(__name__)
CORS(app)
db = DatabaseManager()

# ---------------------------
# Web Routes
# ---------------------------

@app.route("/")
def index():
    return render_template("register.html")

@app.route("/register_user", methods=["POST"])
def register_user():
    data = request.json
    nfc_id = data.get("nfc_id")
    full_name = data.get("full_name")
    username = data.get("username")
    department = data.get("department")
    security_level = data.get("security_level", 1)
    is_admin = data.get("is_admin", False)
    pin = data.get("pin", "0000")

    if not all([nfc_id, full_name, username]):
        return jsonify({"success": False, "msg": "Faltan datos obligatorios"}), 400

    success = db.register_nfc_user_with_pin(
        nfc_id, username, full_name, department, security_level, is_admin, pin
    )

    if success:
        return jsonify({"success": True, "msg": "Usuario registrado correctamente"})
    else:
        return jsonify({"success": False, "msg": "Usuario o tarjeta ya registrada"}), 409

# ---------------------------
# WebSocket Server (para enviar UID al frontend)
# ---------------------------

connected_websockets = set()

async def ws_handler(websocket, path):
    connected_websockets.add(websocket)
    try:
        await websocket.wait_closed()
    finally:
        connected_websockets.remove(websocket)

async def broadcast_nfc_uid(uid):
    if connected_websockets:
        await asyncio.wait([ws.send(f'{{"uid":"{uid}"}}') for ws in connected_websockets])

def nfc_loop():
    reader = ACR122UReader()
    while True:
        uid = reader.wait_for_card()
        if uid:
            asyncio.run(broadcast_nfc_uid(uid))

def start_ws_server():
    asyncio.set_event_loop(asyncio.new_event_loop())
    ws_server = websockets.serve('ws://localhost, 3000')
    asyncio.get_event_loop().run_until_complete(ws_server)
    asyncio.get_event_loop().run_forever()

# ---------------------------
# Ejecutar app
# ---------------------------

if __name__ == "__main__":
    threading.Thread(target=start_ws_server, daemon=True).start()
    threading.Thread(target=nfc_loop, daemon=True).start()
    app.run(debug=True, port=5000)
