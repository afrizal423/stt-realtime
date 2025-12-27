# backend/models_utils.py
import os
import json
import torch
import torchaudio
import requests
from pymongo import MongoClient
from datetime import datetime
from transformers import AutoProcessor, AutoModelForSpeechSeq2Seq, pipeline

# CONFIG - sesuaikan
WHISPER_MODEL = "openai/whisper-large-v3-turbo"
OLLAMA_URL = "http://localhost:11434/api/generate"
MONGO_URI = "mongodb://172.20.35.103:27017/"
MONGO_DB = "stt_chat_db"
MONGO_COLLECTION = "conversations"

# batas durasi audio (safety)
MAX_AUDIO_SECONDS_ALLOWED = 120  # server side safety

# Mongo
mongo = MongoClient(MONGO_URI)
db = mongo[MONGO_DB]
convs = db[MONGO_COLLECTION]

# device
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DTYPE = torch.float16 if DEVICE == "cuda" else torch.float32

print(f"[models_utils] Device: {DEVICE}, dtype: {DTYPE}")
# load whisper (HF offline)
processor = AutoProcessor.from_pretrained(WHISPER_MODEL)
whisper_model = AutoModelForSpeechSeq2Seq.from_pretrained(
    WHISPER_MODEL,
    torch_dtype=DTYPE,
    low_cpu_mem_usage=True,
)
whisper_model.to(DEVICE)
whisper_model.eval()

asr_pipeline = pipeline(
    "automatic-speech-recognition",
    model=whisper_model,
    tokenizer=processor.tokenizer,
    feature_extractor=processor.feature_extractor,
    device=0 if DEVICE == "cuda" else -1,
    chunk_length_s=25,
    generate_kwargs={"language": "id"},
)

def save_audio_bytes_as_wav(b: bytes, out_path: str, target_sr: int = 16000):
    tmp_in = out_path + ".in"
    with open(tmp_in, "wb") as f:
        f.write(b)
    waveform, sr = torchaudio.load(tmp_in)
    if waveform.shape[0] > 1:
        waveform = waveform.mean(dim=0, keepdim=True)
    if sr != target_sr:
        resampler = torchaudio.transforms.Resample(orig_freq=sr, new_freq=target_sr)
        waveform = resampler(waveform)
    torchaudio.save(out_path, waveform, target_sr)
    os.remove(tmp_in)
    duration_seconds = waveform.shape[-1] / float(target_sr)
    return out_path, duration_seconds

def whisper_transcribe(wav_path: str) -> str:
    result = asr_pipeline(wav_path)
    text = result.get("text") if isinstance(result, dict) else str(result)
    return text.strip()

def append_message(session_id: str, role: str, text: str):
    msg = {"role": role, "text": text, "ts": datetime.utcnow()}
    convs.update_one(
        {"_id": session_id},
        {"$push": {"messages": {"$each": [msg], "$slice": -10}}},
        upsert=True,
    )

def get_history(session_id: str):
    doc = convs.find_one({"_id": session_id}, {"messages": 1})
    if not doc or "messages" not in doc:
        return []
    return doc["messages"]

def call_ollama_with_history(session_id: str, user_text: str, model_name: str = "qwen3", timeout: int = 60) -> str:
    history = get_history(session_id)
    prompt_lines = []
    prompt_lines.append("You are an assistant. Use the conversation history below to reply concisely.\n")
    if history:
        prompt_lines.append("Conversation history (most recent last):")
        for m in history:
            if m.get("role") == "user":
                prompt_lines.append(f"User: {m.get('text', '')}")
            else:
                prompt_lines.append(f"Assistant: {m.get('text', '')}")
    prompt_lines.append(f"User: {user_text}")
    prompt_lines.append("Assistant:")
    prompt = "\n".join(prompt_lines)
    payload = {"model": model_name, "prompt": prompt, "stream": False}
    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=timeout)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, dict):
            if "results" in data and isinstance(data["results"], list) and len(data["results"]) > 0:
                return str(data["results"][0].get("text") or data["results"][0].get("response") or data["results"][0])
            if "response" in data:
                return str(data["response"])
            if "text" in data:
                return str(data["text"])
        return json.dumps(data)
    except Exception as e:
        return f"[ollama error] {e}"
