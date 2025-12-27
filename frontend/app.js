// ====== INIT ======
const recordBtn = document.getElementById("recordBtn");
const timerText = document.getElementById("timerText");
const maxTimeEl = document.getElementById("maxTime");
const progressBar = document.getElementById("progressBar");
const chatBox = document.getElementById("chat");

const MAX_DURATION = 60; // seconds
maxTimeEl.textContent = MAX_DURATION + "s";

let ws = null;
let isRecording = false;
let mediaRecorder = null;
let chunks = [];
let timer = 0;
let timerInterval = null;
let sendRecordedAudio = true;

// ====== WEBSOCKET ======
function ensureWS() {
  if (ws && ws.readyState === WebSocket.OPEN) return;

  ws = new WebSocket("ws://172.20.35.103:14022/ws/stt");

  ws.onopen = () => console.log("[ws connected]");
  ws.onclose = () => console.log("[ws disconnected]");
  ws.onerror = () => console.log("[ws error]");

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
		console.log(data);
		// === USER SAID (TRANSCRIPT) ===
		if (data.type === "transcript_raw" && data.text) {
		  appendUser(data.text);
		}

		// === ASSISTANT ===
		if (data.type === "assistant" && data.text) {
		  appendAssistant(data.text);
		}

    } catch {
      console.warn("WS non-JSON ignored:", event.data);
    }
  };
}

// ====== CHAT HELPERS ======
function appendUser(msg) {
  const div = document.createElement("div");
  div.className = "bubble user";
  div.textContent = msg;
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
}

function appendAssistant(msg) {
  const div = document.createElement("div");
  div.className = "bubble assistant";
  div.innerHTML = DOMPurify.sanitize(marked.parse(msg));
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
}

// ====== TIMER ======
function startTimer() {
  timer = 0;
  progressBar.style.width = "0%";
  timerInterval = setInterval(() => {
    timer++;
    timerText.textContent = `${timer.toString().padStart(2, "0")}:00 / ${MAX_DURATION}s`;

    let percent = (timer / MAX_DURATION) * 100;
    progressBar.style.width = percent + "%";

    if (timer >= MAX_DURATION) {
      stopRecording(true);
    }
  }, 1000);
}

function stopTimer() {
  clearInterval(timerInterval);
  progressBar.style.width = "0%";
}

// ====== RECORDING ======
async function startRecording() {
  ensureWS();

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

    mediaRecorder = new MediaRecorder(stream);
    chunks = [];
    sendRecordedAudio = true;

    mediaRecorder.ondataavailable = (e) => chunks.push(e.data);

    mediaRecorder.onstop = async () => {
      stopTimer();

      if (!sendRecordedAudio) return;

      const blob = new Blob(chunks, { type: "audio/webm" });
      // appendUser("[?? Voice Dikirim]");

      if (ws.readyState === WebSocket.OPEN) {
        const buf = await blob.arrayBuffer();
        ws.send(buf);
      }
    };

    mediaRecorder.start();
    isRecording = true;

    recordBtn.textContent = "Stop Rekam";
    recordBtn.classList.add("recording");

    startTimer();

  } catch (err) {
    console.error(err);
  }
}

function stopRecording(force = false) {
  if (!isRecording || !mediaRecorder) return;

  isRecording = false;
  sendRecordedAudio = true;

  mediaRecorder.stop();
  recordBtn.textContent = "Mulai Rekam";
  recordBtn.classList.remove("recording");
}

// ====== BUTTON ======
recordBtn.addEventListener("click", () => {
  if (!isRecording) startRecording();
  else stopRecording(false);
});

// ====== THEME TOGGLE ======
let light = false;
const themeToggle = document.getElementById("themeToggle");

themeToggle.addEventListener("click", () => {
  light = !light;
  document.body.classList.toggle("light", light);

  if (light) {
    themeToggle.textContent = "Dark";
  } else {
    themeToggle.textContent = "Light";
  }
});

// INIT
ensureWS();
