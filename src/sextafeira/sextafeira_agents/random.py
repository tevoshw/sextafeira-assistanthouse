from datetime import datetime
from langchain.tools import tool
from langchain.agents import create_agent
from src.sextafeira.config import model_lite
from src.sextafeira.sextafeira_chatbot.prompts import WORKER1_NUM_RAND_SYSTEM_PROMPT

import random

@tool
def numero_aleatorio(minimo: int = 1, maximo: int = 100) -> int:
    """Sorteia um número inteiro entre minimo e maximo (inclusive)."""
    print(f'Iniciando numero aleatório')
    numero = random.randint(minimo, maximo)
    print(f'Retornando numero aleatório')
    return numero

chatbot = create_agent(
    model=model_lite,
    tools=[numero_aleatorio],  
    system_prompt=WORKER1_NUM_RAND_SYSTEM_PROMPT,
)

