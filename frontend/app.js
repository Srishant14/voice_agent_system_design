/**
 * SwasthyaDesk M1 Frontend (Plain Vanilla JS — zero bundler magic).
 *
 * WHY WE USE `AudioContext` INSTEAD OF `MediaRecorder`:
 * Chrome's `MediaRecorder` outputs compressed WebM/Opus bytes, whereas Gnani STT
 * prefers clean 16 kHz 16-bit mono PCM WAV. Resampling in JS lets students see
 * exact audio framing: sample rate -> 16-bit integers -> 44-byte WAV header.
 */

const pttBtn = document.getElementById("pttBtn");
const sampleBtn = document.getElementById("sampleBtn");
const langSelect = document.getElementById("langSelect");
const statusPill = document.getElementById("statusPill");
const configDot = document.getElementById("configDot");
const configText = document.getElementById("configText");
const micMeter = document.getElementById("micMeter");
const errorBox = document.getElementById("errorBox");
const transcriptBox = document.getElementById("transcriptBox");
const replyBox = document.getElementById("replyBox");
const replyAudio = document.getElementById("replyAudio");
const tokenBadge = document.getElementById("tokenBadge");

let audioCtx = null;
let micStream = null;
let processor = null;
let recordedChunks = [];
let isRecording = false;

async function loadCapabilities() {
  const res = await fetch("/api/v1/capabilities");
  const cfg = await res.json();
  const ready = cfg.gnani_configured && cfg.subq_configured;
  configDot.classList.toggle("warn", !ready);
  configText.textContent = ready
    ? `Ready: Gnani (${cfg.stt_model}/${cfg.tts_model}) + SubQ (${cfg.llm_model})`
    : "Keys missing in .env — UI works, live turns wait for local .env keys";
}

function downsampleTo16k(float32Audio, inputSampleRate) {
  if (inputSampleRate === 16000) return float32Audio;
  const ratio = inputSampleRate / 16000;
  const outLength = Math.round(float32Audio.length / ratio);
  const result = new Float32Array(outLength);
  for (let i = 0; i < outLength; i++) {
    result[i] = float32Audio[Math.min(Math.round(i * ratio), float32Audio.length - 1)];
  }
  return result;
}

function encodeWav16kMono(samples) {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);
  const writeStr = (offset, text) => {
    for (let i = 0; i < text.length; i++) view.setUint8(offset + i, text.charCodeAt(i));
  };
  writeStr(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  writeStr(8, "WAVEfmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, 16000, true);
  view.setUint32(28, 32000, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, samples.length * 2, true);

  let offset = 44;
  for (let i = 0; i < samples.length; i++, offset += 2) {
    const clamped = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(offset, clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff, true);
  }
  return new Blob([view], { type: "audio/wav" });
}

async function startRecording() {
  if (isRecording) return;
  errorBox.textContent = "";
  recordedChunks = [];
  isRecording = true;
  pttBtn.classList.add("recording");
  pttBtn.textContent = "Listening... Release to Send";
  statusPill.textContent = "Recording 16 kHz mic audio...";

  micStream = await navigator.mediaDevices.getUserMedia({
    audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  });
  audioCtx = new AudioContext();
  const source = audioCtx.createMediaStreamSource(micStream);
  processor = audioCtx.createScriptProcessor(4096, 1, 1);

  processor.onaudioprocess = (event) => {
    if (!isRecording) return;
    const channelData = event.inputBuffer.getChannelData(0);
    recordedChunks.push(new Float32Array(channelData));
    let peak = 0;
    for (let i = 0; i < channelData.length; i++) peak = Math.max(peak, Math.abs(channelData[i]));
    micMeter.style.width = `${Math.min(100, Math.round(peak * 220))}%`;
  };
  source.connect(processor);
  processor.connect(audioCtx.destination);
}

async function stopAndSend() {
  if (!isRecording) return;
  isRecording = false;
  pttBtn.classList.remove("recording");
  pttBtn.textContent = "Hold to Speak (or Hold Spacebar)";
  micMeter.style.width = "0%";
  statusPill.textContent = "Sending audio to FastAPI -> Gnani -> SubQ...";

  processor?.disconnect();
  micStream?.getTracks().forEach((t) => t.stop());
  const sampleRate = audioCtx ? audioCtx.sampleRate : 48000;
  await audioCtx?.close();

  const totalLen = recordedChunks.reduce((acc, c) => acc + c.length, 0);
  const merged = new Float32Array(totalLen);
  let pos = 0;
  for (const chunk of recordedChunks) {
    merged.set(chunk, pos);
    pos += chunk.length;
  }
  const wavBlob = encodeWav16kMono(downsampleTo16k(merged, sampleRate));
  await sendWavTurn(wavBlob);
}

async function sendWavTurn(wavBlob) {
  const form = new FormData();
  form.append("audio", wavBlob, "mic.wav");
  form.append("language_code", langSelect.value);

  try {
    const res = await fetch("/api/v1/voice-turn", { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Voice turn failed");

    transcriptBox.textContent = data.transcript || "(empty speech detected)";
    replyBox.textContent = data.reply_text;
    replyAudio.src = `data:${data.audio_content_type};base64,${data.audio_base64}`;
    replyAudio.play().catch(() => {});

    const m = data.metrics;
    const maxMs = Math.max(m.total_ms, 1);
    document.getElementById("msStt").textContent = `${m.stt_ms} ms`;
    document.getElementById("msLlm").textContent = `${m.llm_ms} ms`;
    document.getElementById("msTts").textContent = `${m.tts_ms} ms`;
    document.getElementById("msTotal").textContent = `${m.total_ms} ms`;
    document.getElementById("barStt").style.width = `${(m.stt_ms / maxMs) * 100}%`;
    document.getElementById("barLlm").style.width = `${(m.llm_ms / maxMs) * 100}%`;
    document.getElementById("barTts").style.width = `${(m.tts_ms / maxMs) * 100}%`;
    document.getElementById("barTotal").style.width = "100%";
    tokenBadge.textContent = `Model: ${m.llm_model} | Tokens: ${m.input_tokens} in / ${m.output_tokens} out`;
    statusPill.textContent = `Done in ${m.total_ms} ms`;
  } catch (err) {
    errorBox.textContent = err.message;
    statusPill.textContent = "Turn failed — see message above";
  }
}

sampleBtn?.addEventListener("click", async () => {
  errorBox.textContent = "";
  statusPill.textContent = "Running sample Hinglish clip -> FastAPI -> Gnani -> SubQ...";
  try {
    const clip = await fetch("/sample_data/hinglish_fasting_query.wav");
    if (!clip.ok) throw new Error("Sample audio clip not found.");
    await sendWavTurn(await clip.blob());
  } catch (err) {
    errorBox.textContent = err.message;
    statusPill.textContent = "Sample test failed";
  }
});

pttBtn.addEventListener("mousedown", startRecording);
pttBtn.addEventListener("mouseup", stopAndSend);
pttBtn.addEventListener("touchstart", (e) => { e.preventDefault(); startRecording(); });
pttBtn.addEventListener("touchend", (e) => { e.preventDefault(); stopAndSend(); });
window.addEventListener("keydown", (e) => { if (e.code === "Space" && !e.repeat) { e.preventDefault(); startRecording(); } });
window.addEventListener("keyup", (e) => { if (e.code === "Space") { e.preventDefault(); stopAndSend(); } });

loadCapabilities();
