# backend/main.py
import os
import uuid
import asyncio
from typing import List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from models_utils import (
    save_audio_bytes_as_wav,
    whisper_transcribe,
    call_ollama_with_history,
    append_message,
    MAX_AUDIO_SECONDS_ALLOWED,
)
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("stt-backend")

app = FastAPI(title="STT-Voice Chat Backend")

# jika ingin pake static files dari frontend, uncomment baris ini
# app.mount("/static", StaticFiles(directory="../frontend"), name="static")

# Keep track of active sessions (session_id -> metadata)
active_sessions = {}  # session_id -> {"ws": websocket, "connected_at": ts}

@app.get("/active_users")
async def get_active_users():
    """
    Return list untuk melihat user aktif saat ini
    """
    session_ids: List[str] = list(active_sessions.keys())
    return JSONResponse({"active_users": session_ids, "count": len(session_ids)})


@app.websocket("/ws/stt")
async def websocket_stt(websocket: WebSocket):
    """
    WebSocket endpoint untuk STT dan chat dengan Ollama
    1. Terima audio blob dari client
    2. Simpan sebagai WAV sementara
    3. Transkrip dengan Whisper
    4. Kirim teks ke Ollama dengan history
    5. Kirim balasan Ollama ke client
    6. Hapus file WAV sementara
    7. Ulangi langkah di atas untuk audio berikutnya
    8. Handler pesan teks (ping / kontrol) dari client
    9. Bersihkan sesi saat disconnect
    """
    await websocket.accept()
    session_id = uuid.uuid4().hex
    logger.info(f"[WS] Client connected, session_id={session_id}")

    # store session
    active_sessions[session_id] = {"connected_at": asyncio.get_event_loop().time()}

    # send session id to client
    await websocket.send_json({"type": "session", "session_id": session_id})

    try:
        while True:
            msg = await websocket.receive()

            # Binary audio blob received
            if "bytes" in msg:
                b = msg["bytes"]
                tmp_base = f"/tmp/{uuid.uuid4().hex}"
                wav_path = tmp_base + ".wav"
                try:
                    wav_path_saved, duration = save_audio_bytes_as_wav(b, wav_path)
                except Exception as e:
                    await websocket.send_json({"type": "error", "message": f"failed save audio: {e}"})
                    logger.exception("save audio failed")
                    continue

                # Server-side safety: if audio too long, reject
                if duration > MAX_AUDIO_SECONDS_ALLOWED:
                    try:
                        os.remove(wav_path_saved)
                    except:
                        pass
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Audio terlalu panjang ({int(duration)}s). Batas maksimum {MAX_AUDIO_SECONDS_ALLOWED}s."
                    })
                    logger.info(f"session {session_id} sent too long audio: {duration}s")
                    continue

                await websocket.send_json({"type": "status", "message": "audio_received", "duration_s": duration})

                # Transcribe
                await websocket.send_json({"type": "status", "message": "transcribing"})
                try:
                    raw_text = whisper_transcribe(wav_path_saved)
                except Exception as e:
                    await websocket.send_json({"type": "error", "message": f"transcribe error: {e}"})
                    logger.exception("transcribe error")
                    try:
                        os.remove(wav_path_saved)
                    except:
                        pass
                    continue

                # Save user message to Mongo
                append_message(session_id, "user", raw_text)
                await websocket.send_json({"type": "transcript_raw", "text": raw_text})

                # Call Ollama with history
                await websocket.send_json({"type": "status", "message": "calling_ollama"})
                ollama_reply = call_ollama_with_history(session_id, raw_text, model_name="qwen3")
                append_message(session_id, "assistant", ollama_reply)

                # send assistant to client
                await websocket.send_json({"type": "assistant", "text": ollama_reply})

                # cleanup
                try:
                    os.remove(wav_path_saved)
                except:
                    pass

            # Text messages (ping / control)
            elif "text" in msg:
                txt = msg["text"]
                if txt == "PING":
                    await websocket.send_json({"type": "pong", "text": "pong"})
                else:
                    await websocket.send_json({"type": "pong", "text": txt})

            else:
                await asyncio.sleep(0.01)

    except WebSocketDisconnect:
        logger.info(f"[WS] Client disconnected, session_id={session_id}")
    except Exception as e:
        logger.exception("WebSocket error")
    finally:
        # ensure session removed
        if session_id in active_sessions:
            del active_sessions[session_id]
        try:
            await websocket.close()
        except:
            pass
