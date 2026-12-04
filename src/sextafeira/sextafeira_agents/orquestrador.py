from langchain.agents import create_agent
from src.sextafeira.config import model_lite
from src.sextafeira.sextafeira_chatbot.prompts import ORQUESTRADOR_SYSTEM_PROMPT 
from src.sextafeira.memory.checkpointer import saver
from langchain.tools import tool
import random
from typing import Literal
from pydantic import BaseModel
import httpx

class RespostaAgente(BaseModel):
    agente: str
    sucesso: bool
    resposta: str | None = None
    erro: str | None = None



@tool
def a2a(agente: Literal['data', 'random'], task: str,) -> RespostaAgente: 
    """ Gerencia o controle de agentes caso seja necessário o uso deles
        agente worker1 = sorteia numeros aleatorios
        agente worker2 = descobre o dia de hoje
    
    """

    print(f'Função chamada A2A, agente: {agente}, task: {task}')

    endpoints = {
        'data': '/worker_datetime',
        'random': '/worker_random'
    }

    BASE_URL = "http://127.0.0.1:8000"


    r = httpx.post(
        BASE_URL + endpoints[agente],
        params = {'pergunta': task},
        timeout = 20
    )

    dados = r.json()
    result = dados['resposta']['messages'][-1]
    return result


agente_orquestrador = create_agent(
    model=model_lite,
    tools=[a2a],  
    system_prompt=ORQUESTRADOR_SYSTEM_PROMPT,
)

