import asyncio
import json
from smartcard.System import readers
from smartcard.util import toHexString
import websockets

# Solo necesario si ejecutas en Jupyter o entornos con loop activo
try:
    import nest_asyncio
    nest_asyncio.apply()
except ImportError:
    pass  # no pasa nada si no está instalado

async def read_uid():
    r = readers()
    if not r:
        print("⚠️ No hay lector NFC conectado.")
        return
    reader = r[0]
    connection = reader.createConnection()
    connection.connect()
    print(f"✅ Lector conectado: {reader}")

    last_uid = None
    while True:
        try:
            uid_apdu = [0xFF, 0xCA, 0x00, 0x00, 0x00]
            data, sw1, sw2 = connection.transmit(uid_apdu)
            if sw1 == 0x90 and sw2 == 0x00:
                uid = toHexString(data).replace(" ", "")
                if uid != last_uid:
                    print(f"🎫 Tarjeta detectada: {uid}")
                    last_uid = uid
                    yield uid
        except Exception as e:
            # evita que el bucle se rompa
            pass
        await asyncio.sleep(1)

async def handler(websocket):
    print(f"Cliente conectado: {websocket.remote_address}")
    try:
        async for uid in read_uid():
            await websocket.send(json.dumps({"uid": uid}))
    except websockets.exceptions.ConnectionClosed:
        print("Cliente desconectado")

async def main():
    server = await websockets.serve(handler, "localhost", 8000)
    print("🌐 Servidor WebSocket activo en ws://localhost:8000")
    await server.wait_closed()

if __name__ == "__main__":
    # Ejecuta el loop de forma compatible con Jupyter / VS Code
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
