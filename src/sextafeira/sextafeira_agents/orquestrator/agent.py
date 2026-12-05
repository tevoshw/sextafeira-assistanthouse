from langchain.agents import create_agent
from src.sextafeira.config.config import model_lite
from src.sextafeira.config.prompts import ORQUESTRADOR_SYSTEM_PROMPT 
from langchain.tools import tool
from typing import Literal
import requests


@tool
def abrir_fechar(action: str, room: str, object: str):
    """Abre ou fecha um objeto de um cômodo da casa, como porta, janela ou cortina.
    action: 'abrir' ou 'fechar'.
    room: nome do cômodo, por exemplo 'sala' ou 'quarto'.
    object: nome do objeto, por exemplo 'porta' ou 'janela'.
    """
    return {
        'action': action,
        'room': room,
        'object': object
    }

@tool
def ligar_desligar(action: str, room: str):
    """Liga ou desliga os dispositivos de um cômodo, como luzes e tomadas.
    action: 'ligar' ou 'desligar'.
    room: nome do cômodo, por exemplo 'sala' ou 'quarto'.
    """
    return {
        'action': action,
        'room': room
    }



agente_orquestrador = create_agent(
    model=model_lite,
    tools=[abrir_fechar, ligar_desligar],  
    system_prompt=ORQUESTRADOR_SYSTEM_PROMPT,
)

