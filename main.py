from langchain_core.messages import HumanMessage
import asyncio
import time
from fastapi import FastAPI
from pydantic import BaseModel
from src.sextafeira.sextafeira_agents.orquestrador import agente_orquestrador
from src.sextafeira.sextafeira_agents.date import agente_datetime

app = FastAPI()
@app.get("/")
def raiz():
    return {"status": "ok"}

@app.post('/orquestrador')
def orquestrador(pergunta: str):

    response = agente_orquestrador.invoke({
        'messages': [
            HumanMessage(pergunta)
        ]
    })
    
    response = response['messages'][-1].content[0]['text']

    return {
        'resposta': response
    }

@app.post('/worker_datetime')
def datetime(pergunta: str):

    print(f'Pergunta que chega pro agente DATETIME: {pergunta}')

    response = agente_datetime.invoke({
        'messages': [
            HumanMessage(pergunta)
        ]
    })

    return {
        'resposta': response
    }

@app.post('/worker_random')
def random(pergunta: str):

    print