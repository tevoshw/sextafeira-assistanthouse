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
import queue
import re
import threading
import time
import traceback
import unicodedata
import uuid
from collections import deque

# --- DLLs do CUDA (só registra se o pacote nvidia estiver instalado) ---
_PASTA_NVIDIA = r"C:\Users\tevos\OneDrive\Área de Trabalho\SextaFeira Pessoal\.venv\Lib\site-packages\nvidia"
if os.path.isdir(_PASTA_NVIDIA):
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
TIMEOUT_ACORDADO_S = 20
MIN_PALAVRAS_FRASE_BOA = 2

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
thread_id = str(uuid.uuid4())
lock_estado = threading.Lock()
falando_tts = threading.Event()   # indica que a Maria está falando

# Texto que a Maria acabou de falar, para descartar o eco na transcrição
ultimo_falado = ""
lock_falado = threading.Lock()

fila_transcricao = queue.Queue()
fila_fala = queue.Queue()

# Fila de turnos do state 2: deque com lock, para permitir imprimir sem consumir
fila_turnos = deque()
lock_turnos = threading.Lock()
evento_turno = threading.Event()


def cuda_disponivel() -> bool:
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


def carregar_modelo():
    if cuda_disponivel():
        try:
            m = WhisperModel("small", device="cuda", compute_type="float16")
            _ = list(m.transcribe(np.zeros(SR, dtype=np.float32), language="pt")[0])
            print("✅ Usando GPU (cuda).", flush=True)
            return m
        except Exception as e:
            print(f"⚠️  CUDA falhou ({str(e)[:120]}). Usando CPU.", flush=True)
    else:
        print("ℹ️  CUDA não encontrado. Usando CPU.", flush=True)

    m = WhisperModel("small", device="cpu", compute_type="int8")
    _ = list(m.transcribe(np.zeros(SR, dtype=np.float32), language="pt")[0])
    return m


def normalizar(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def falar_texto(texto):
    # Motor novo a cada fala, para o SAPI não ignorar as seguintes
    global ultimo_falado
    with lock_falado:
        ultimo_falado = normalizar(texto)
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


def falador():
    while True:
        texto = fila_fala.get()
        try:
            if texto is None:
                break
            falar_texto(texto)
        except Exception:
            traceback.print_exc()
        finally:
            fila_fala.task_done()


def mudar_estado(novo):
    # chamada sempre com lock_estado travado
    global estado
    if estado == novo:
        return
    estado = novo
    print(f"state {novo}", flush=True)
    if novo == ACORDADO:
        fila_fala.put("Oi estou acordado")
    else:
        fila_fala.put("Tchau voltando a dormir")


def achar_ativacao(t: str) -> str | None:
    # retorna o que vem depois da palavra de ativação, ou None se não houver
    for w in sorted(WAKES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(w)}\b", t):
            return t.split(w, 1)[1].strip()
    return None


def frase_boa(t: str) -> bool:
    return len(t.split()) >= MIN_PALAVRAS_FRASE_BOA


def responder_turno(pergunta: str) -> str:
    # Substitua pelo agente real. Exemplo com o orquestrador:
    # from langchain_core.messages import HumanMessage
    # r = agente_orquestrador.invoke(
    #     {"messages": [HumanMessage(content=pergunta)]},
    #     {"configurable": {"thread_id": thread_id}},
    # )
    # return r["messages"][-1].content
    return f"Você disse: {pergunta}"  # teste enquanto o agente não está ligado


def mostrar_fila():
    # chamada com lock_turnos travado
    itens = list(fila_turnos)
    print(f"📋 fila de turnos ({len(itens)}): {itens}", flush=True)


def colocar_na_fila(texto: str):
    with lock_turnos:
        fila_turnos.append(texto)
        mostrar_fila()
    evento_turno.set()


def retirar_da_fila() -> str:
    while True:
        with lock_turnos:
            if fila_turnos:
                texto = fila_turnos.popleft()
                mostrar_fila()
                if not fila_turnos:
                    evento_turno.clear()
                return texto
        evento_turno.wait()


def trabalhador_turnos():
    # um turno por vez, na ordem de chegada
    while True:
        texto = retirar_da_fila()
        try:
            fila_fala.put(responder_turno(texto))
        except Exception:
            traceback.print_exc()
            fila_fala.put("Não consegui responder a isso.")


def estado_2(texto: str):
    # toda frase no state 2 entra na fila, em ordem
    colocar_na_fila(texto)


def transcritor():
    global ativado_em, ultima_frase_boa, thread_id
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

            # descarta o eco da própria fala da Maria
            with lock_falado:
                eco = ultimo_falado
            if eco and (t == eco or (falando_tts.is_set() and t and t in eco)):
                print(f"(eco da fala ignorado: {texto})", flush=True)
                continue

            agora = time.monotonic()
            print(f"🗣️  [state {estado}] {texto}", flush=True)

            with lock_estado:
                if estado == DORMINDO:
                    resto = achar_ativacao(t)
                    if resto is not None:
                        ativado_em = agora
                        ultima_frase_boa = agora
                        thread_id = str(uuid.uuid4())
                        mudar_estado(ACORDADO)
                        # a frase de ativação entra na fila de turnos, na ordem
                        estado_2(resto if resto else texto)
                else:
                    estado_2(t)
                    if frase_boa(t):
                        ultima_frase_boa = agora

        except Exception:
            traceback.print_exc()
        finally:
            fila_transcricao.task_done()


def vigiar_cronometro():
    # a cada segundo mostra o tempo ativo; após 20 s sem frase boa, volta a dormir
    while True:
        time.sleep(1)
        with lock_estado:
            if estado != ACORDADO:
                continue
            agora = time.monotonic()
            print(f"⏱️  ativo há {int(agora - ativado_em)}s", flush=True)
            if agora - ultima_frase_boa > TIMEOUT_ACORDADO_S:
                mudar_estado(DORMINDO)


# --- Inicialização ---
modelo = carregar_modelo()

threading.Thread(target=falador, daemon=True).start()
threading.Thread(target=transcritor, daemon=True).start()
threading.Thread(target=vigiar_cronometro, daemon=True).start()
threading.Thread(target=trabalhador_turnos, daemon=True).start()

fila_fala.put("modelo carregado e pronto para usar")
print(f"state {estado}", flush=True)

tam = int(SR * BLOCO_S)
blocos, falando, silencio, duracao = [], False, 0.0, 0.0

try:
    with sd.InputStream(samplerate=SR, channels=1, dtype="float32") as stream:
        while True:
            audio, _ = stream.read(tam)
            audio = audio[:, 0]

            # o microfone continua sendo lido mesmo enquanto a Maria fala;
            # o eco é filtrado na transcrição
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
    print("\nEncerrando...", flush=True)
    fila_transcricao.put(None)
    fila_fala.put(None)