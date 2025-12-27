# STT Realtime Voice Chat

Proyek ini adalah aplikasi Chat berbasis Suara (Voice Chat) real-time yang menggunakan teknologi Speech-to-Text (STT) untuk mengubah ucapan menjadi teks, kemudian direspon oleh AI menggunakan Large Language Model (LLM).

## 🚀 Fitur Utama

- **Real-time Speech-to-Text**: Menggunakan model Whisper (`whisper-large-v3-turbo`) untuk transkripsi yang cepat dan akurat.
- **AI Conversation**: Terintegrasi dengan Ollama untuk memberikan respon cerdas berdasarkan riwayat percakapan.
- **Riwayat Percakapan**: Menyimpan chat di MongoDB sehingga AI memiliki konteks dari pesan sebelumnya.
- **UI**: Frontend yang responsif dan mendukung mode gelap/terang.
- **WebSocket**: Pengiriman data audio dan teks yang efisien melalui WebSocket.

## 🛠️ Teknologi yang Digunakan

### Backend:
- **Python 3.10+**
- **FastAPI**: Framework web untuk performa tinggi.
- **Transformers (HuggingFace)**: Menjalankan model Whisper.
- **PyTorch**: Backend komputasi untuk model AI (mendukung CUDA).
- **MongoDB**: Penyimpanan riwayat percakapan.
- **Ollama**: Menjalankan model LLM (seperti Qwen) secara lokal.

### Frontend:
- **HTML5 & CSS3** (Custom UI dengan variabel CSS)
- **Vanilla JavaScript**
- **Web Audio API & MediaRecorder**: Untuk merekam audio dari browser.
- **WebSocket API**: Untuk komunikasi dua arah dengan server.

## 📋 Prasyarat

Sebelum menjalankan proyek ini, pastikan kamu telah menginstal:
1.  **Python 3.10** atau lebih baru.
2.  **MongoDB** (berjalan di default port atau sesuaikan URI).
3.  **Ollama** (untuk menjalankan model LLM).
4.  **FFmpeg** (diperlukan oleh `torchaudio` untuk pengolahan file audio).

## 🔧 Instalasi & Persiapan

### 1. Clone Repositori
```bash
git clone <repository-url>
cd stt-realtime
```

### 2. Persiapan Backend
Masuk ke direktori backend dan instal dependensi:
```bash
cd backend
pip install -r requirements.txt
```

Pastikan kamu memiliki model LLM di Ollama (misalnya `qwen3` atau sesuaikan di `models_utils.py`):
```bash
ollama pull qwen3
```

### 3. Konfigurasi
Buka `backend/models_utils.py` dan sesuaikan konfigurasi berikut jika diperlukan:
- `MONGO_URI`: Alamat server MongoDB kamu.
- `OLLAMA_URL`: Alamat API Ollama.
- `WHISPER_MODEL`: Model Whisper yang ingin digunakan.

## 🚀 Menjalankan Aplikasi

### 1. Jalankan Backend
Di dalam folder `backend`, jalankan perintah:
```bash
python main.py
# ATAU jika menggunakan uvicorn langsung:
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Jalankan Frontend
kamu bisa membuka file `frontend/index.html` langsung di browser, atau menggunakan live server. Pastikan alamat WebSocket di `frontend/app.js` sudah sesuai dengan alamat backend kamu.

## 📝 Cara Penggunaan
1. Buka aplikasi di browser.
2. Klik tombol **"Mulai Rekam"**.
3. Bicara melalui mikrofon.
4. Klik **"Stop"** atau tunggu hingga batas waktu maksimal.
5. Sistem akan mengirim audio, melakukan transkripsi, dan menampilkan balasan dari AI.

## 📽️ Demo
[![Preview](https://drive.google.com/thumbnail?id=1HPLcHc0--eR7kRniZzGq23Ivgymkz4Hg)](
https://drive.google.com/file/d/1HPLcHc0--eR7kRniZzGq23Ivgymkz4Hg/view)
