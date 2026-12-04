import numpy as np
import sounddevice as sd
import requests
import pyttsx3
from faster_whisper import WhisperModel


SR = 16000
BLOCO_S = 0.03
LIMIAR = 0.01
SILENCIO_MAX_S = 1.0
MAX_FALA_S = 20

modelo_stt = WhisperModel("small", device="cpu", compute_type="int8")
_ = list(modelo_stt.transcribe(np.zeros(SR, dtype=np.float32), language="pt")[0])
print("✅ Whisper na CPU.", flush=True)


def falar(texto):
    engine = pyttsx3.init()
    voz = next(
        (v for v in engine.getProperty("voices")
         if "pt" in v.id.lower() or "brazil" in v.name.lower() or "portugu" in v.name.lower()),
        None,
    )
    if voz:
        engine.setProperty("voice", voz.id)
    engine.setProperty("rate", 170)
    engine.say(texto)
    engine.runAndWait()
    engine.stop()


tam = int(SR * BLOCO_S)
blocos, falando, silencio, duracao = [], False, 0.0, 0.0

print("🎙️  Fale agora", flush=True)

with sd.InputStream(samplerate=SR, channels=1, dtype="float32") as stream:
    while True:
        audio, _ = stream.read(tam)
        audio = audio[:, 0]
        volume = np.sqrt(np.mean(audio ** 2))

        if volume > LIMIAR:
            if not falando:
                print("🟢 Pode falar, estou gravando...", flush=True)
                falando = True
            silencio = 0.0
            blocos.append(audio)
            duracao += BLOCO_S
        elif falando:
            blocos.append(audio)
            silencio += BLOCO_S
            duracao += BLOCO_S
            if silencio >= SILENCIO_MAX_S or duracao >= MAX_FALA_S:
                fala_gravada = np.ascontiguousarray(np.concatenate(blocos), dtype=np.float32)
                print(f"🔴 Fala salva na variável ({duracao:.1f}s)", flush=True)
                break

segmentos, _ = modelo_stt.transcribe(fala_gravada, language="pt")
texto = " ".join(s.text.strip() for s in segmentos).strip()
print(f"Você falou: {texto}", flush=True)

r = requests.post(
    "http://127.0.0.1:8000/orquestrador",
    params={"pergunta": texto},
    timeout=60,
)
r.raise_for_status()
resposta = r.json()["resposta"]

print(f"Resposta: {resposta}", flush=True)
falar(resposta)