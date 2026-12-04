from langchain.tools import tool
from langchain.agents import create_agent
from src.sextafeira.config.config import model_lite
from src.sextafeira.config.prompts import WORKER_ASSISTANT


agent_worker_assistant = create_agent(
    model=model_lite,
    tools=[],  
    system_prompt=WORKER_ASSISTANT,
)

