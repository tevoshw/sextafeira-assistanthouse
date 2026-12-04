from langchain.tools import tool
from langchain.agents import create_agent
from src.sextafeira.config.config import model_lite
from src.sextafeira.config.prompts import WORKER_HOUSE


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

agent_worker_house = create_agent(
    model=model_lite,
    tools=[ligar_desligar, abrir_fechar],  
    system_prompt=WORKER_HOUSE,
)

