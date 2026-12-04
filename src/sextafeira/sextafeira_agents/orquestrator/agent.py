from langchain.agents import create_agent
from src.sextafeira.config.config import model_lite
from src.sextafeira.config.prompts import ORQUESTRADOR_SYSTEM_PROMPT 
from langchain.tools import tool
from typing import Literal
import requests


@tool
def a2a(agent: Literal['worker_house', 'worker_assistant'], task: str):
    """ 
    Essa função permite fazer A2A (Conversar com outros agentes)
    Existem 2 agentes disponiveis:
        - worker_house: o agente para controlar coisas da casa, como abrir/fechar, desligar/ligar coisas
        - worker_assistant: o agente para responder perguntas/duvidas/curiosidades e mais

    Caso a query seja sobre dúvidas/ações de casa, utilize essa função. Passando o nome do agente escolhido e a task que ele deve fazer
    """

    print(f'Agente: {agent}')
    print(f'Task: {task}')

    r = requests.post(
    f'http://127.0.0.1:8000/{agent}',
    params = {'pergunta': task},
    timeout=30)

    dados = r.json()
    return dados


def define_state(response: str):
    """
    Essa tool serve para encerrar o seu estado acordado, caso nada novo seja repetido 

    """



agente_orquestrador = create_agent(
    model=model_lite,
    tools=[a2a],  
    system_prompt=ORQUESTRADOR_SYSTEM_PROMPT,
)

