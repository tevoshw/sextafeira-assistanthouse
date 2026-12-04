from faster_whisper.transcribe import Segment

from langchain_core.messages import HumanMessage
from fastapi import FastAPI
from src.sextafeira.sextafeira_agents.orquestrator.api import router as orquestrator_router
from src.sextafeira.sextafeira_agents.worker_house.api import router as house_router
from src.sextafeira.sextafeira_agents.worker_assistant.api import router as assistant_router

app = FastAPI()
app.include_router(house_router)
app.include_router(assistant_router)
app.include_router(orquestrator_router)
