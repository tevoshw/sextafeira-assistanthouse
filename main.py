from fastapi import FastAPI
from src.sextafeira.sextafeira_agents.orquestrator.api import router as orquestrator_router


app = FastAPI()
app.include_router(orquestrator_router)

