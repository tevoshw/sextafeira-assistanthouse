from datetime import datetime
from langchain.tools import tool
from langchain.agents import create_agent
from src.sextafeira.config import model_lite
from src.sextafeira.sextafeira_chatbot.prompts import WORKER2_DATETIME_SYSTEM_PROMPT



@tool   
def data_e_dia_semana() -> str:
    """Retorna a data atual e o dia da semana."""

    print(f'Função DATETIME chamada')
    dia = datetime.now().strftime("%d/%m/%Y - %A")

    return dia


agente_datetime = create_agent(
    model=model_lite,
    tools=[data_e_dia_semana],  
    system_prompt=WORKER2_DATETIME_SYSTEM_PROMPT,
)

