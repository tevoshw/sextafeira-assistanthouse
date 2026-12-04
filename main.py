from faster_whisper.transcribe import Segment

from langchain_core.messages import HumanMessage
from fastapi import FastAPI
from src.sextafeira.sextafeira_agents.orquestrator.api import router as orquestrator_router
from src.sextafeira.sextafeira_agents.worker_house.api import router as house_router
from src.sextafeira.sextafeira_agents.worker_assistant.api import router as assistant_router

#app = FastAPI()
#app.include_router(house_router)
#app.include_router(assistant_router)
#app.include_router(orquestrator_router)

import os
import glob
import time

import os
import glob
import queue
import re
import threading
import time
import traceback
import unicodedata
import os
import glob
import queue
import re
import threading
import time
import traceback
import unicodedata

# --- DLLs do CUDA ---
_PASTA_NVIDIA = r"C:\Users\tevos\OneDrive\Área de Trabalho\SextaFeira Pessoal\.venv\Lib\site-packages\nvidia"
_pastas_bin = glob.glob(os.path.join(_PASTA_NVIDIA, "*", "bin"))
for _pasta in _pastas_bin:
    os.add_dll_directory(_pasta)
os.environ["PATH"] = os.pathsep.join(_pastas_bin) + os.pathsep + os.environ["PATH"]

import numpy as np
import sounddevice as sd
import pyttsx3
from faster_whisper import WhisperModel

# --- Configuração ---
SR = 16000
BLOCO_S = 0.03
LIMIAR = 0.01
SILENCIO_MAX_S = 1.0
MIN_FALA_S = 0.3
MAX_FALA_S = 20
TIMEOUT_ACORDADO_S = 20       # sem frases boas por esse tempo, volta a dormir
MIN_PALAVRAS_FRASE_BOA = 2    # frase com menos palavras que isso não conta como boa

WAKES = [
    "oi sexta feira", "oi sexta", "ola sexta feira", "ola sexta",
    "oi sextafeira", "ola sextafeira", "sexta feira", "sexta", "sextafeira",
]

# --- Estados ---
DORMINDO = 1
ACORDADO = 2

estado = DORMINDO
ativado_em = 0.0
ultima_frase_boa = 0.0
lock_estado = threading.Lock()
falando_tts = threading.Event()   # enquanto a voz fala, o microfone é descartado

fila_transcricao = queue.Queue()


def falar_texto(texto):
    # Motor novo a cada fala, para o SAPI não ignorar as seguintes
    falando_tts.set()
    try:
        v = pyttsx3.init()
        v.setProperty("rate", 170)
        for voz in v.getProperty("voices"):
            if "maria" in voz.name.lower():
                v.setProperty("voice", voz.id)
                break
        v.say(texto)
        v.runAndWait()
        v.stop()
    finally:
        falando_tts.clear()


def carregar_modelo():
    try:
        m = WhisperModel("small", device="cuda", compute_type="float16")
        _ = list(m.transcribe(np.zeros(SR, dtype=np.float32), language="pt")[0])
        return m
    except Exception as e:
        print(f"⚠️  GPU falhou ({str(e)[:120]}). Usando CPU.", flush=True)
        m = WhisperModel("small", device="cpu", compute_type="int8")
        _ = list(m.transcribe(np.zeros(SR, dtype=np.float32), language="pt")[0])
        return m


def mudar_estado(novo):
    # chamada sempre com lock_estado travado
    global estado
    if estado != novo:
        estado = novo
        print(f"state {novo}", flush=True)


def normalizar(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def achar_ativacao(t: str) -> str | None:
    # retorna o que vem depois da palavra de ativação, ou None se não houver
    for w in sorted(WAKES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(w)}\b", t):
            return t.split(w, 1)[1].strip()
    return None


def frase_boa(t: str) -> bool:
    return len(t.split()) >= MIN_PALAVRAS_FRASE_BOA


def transcritor():
    global ativado_em, ultima_frase_boa
    while True:
        trecho = fila_transcricao.get()
        try:
            if trecho is None:
                break

            segmentos, _ = modelo.transcribe(
                trecho, language="pt", beam_size=1,
                vad_filter=True, condition_on_previous_text=False,
            )
            texto = " ".join(s.text.strip() for s in segmentos).strip()
            if not texto:
                continue

            t = normalizar(texto)
            agora = time.monotonic()

            with lock_estado:
                if estado == DORMINDO:
                    if achar_ativacao(t) is not None:
                        ativado_em = agora
                        ultima_frase_boa = agora
                        mudar_estado(ACORDADO)
                else:
                    if frase_boa(t):
                        ultima_frase_boa = agora

        except Exception:
            traceback.print_exc()
        finally:
            fila_transcricao.task_done()


def vigiar_cronometro():
    # roda a cada segundo: mostra o tempo ativo e desativa após 20 s sem frases boas
    while True:
        time.sleep(1)
        with lock_estado:
            if estado != ACORDADO:
                continue
            agora = time.monotonic()
            print(f"⏱️  ativo há {int(agora - ativado_em)}s", flush=True)
            if agora - ultima_frase_boa > TIMEOUT_ACORDADO_S:
                mudar_estado(DORMINDO)


threading.Thread(target=transcritor, daemon=True).start()
threading.Thread(target=vigiar_cronometro, daemon=True).start()

modelo = carregar_modelo()
falar_texto("modelo carregado e pronto para usar")

print(f"state {estado}", flush=True)

tam = int(SR * BLOCO_S)
blocos, falando, silencio, duracao = [], False, 0.0, 0.0

try:
    with sd.InputStream(samplerate=SR, channels=1, dtype="float32") as stream:
        while True:
            audio, _ = stream.read(tam)
            audio = audio[:, 0]

            # enquanto a voz fala, descarta o áudio para não captar a própria voz
            if falando_tts.is_set():
                blocos, falando, silencio, duracao = [], False, 0.0, 0.0
                continue

            volume = np.sqrt(np.mean(audio ** 2))

            if volume > LIMIAR:
                falando = True
                silencio = 0.0
                blocos.append(audio)
                duracao += BLOCO_S
            elif falando:
                blocos.append(audio)
                silencio += BLOCO_S
                duracao += BLOCO_S
                if silencio >= SILENCIO_MAX_S or duracao >= MAX_FALA_S:
                    if duracao >= MIN_FALA_S:
                        fila_transcricao.put(
                            np.ascontiguousarray(np.concatenate(blocos), dtype=np.float32)
                        )
                    blocos, falando, silencio, duracao = [], False, 0.0, 0.0

except KeyboardInterrupt:
    fila_transcricao.put(None)