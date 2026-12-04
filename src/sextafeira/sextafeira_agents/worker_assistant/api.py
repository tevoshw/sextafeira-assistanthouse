from src.sextafeira.sextafeira_agents.worker_assistant.agent import agent_worker_assistant
from langchain.messages import HumanMessage
from fastapi import APIRouter

router = APIRouter()

@router.post('/worker_assistant')
def worker_house(pergunta: str):
    config = {'configurable': {'thread_id': 'teste'}}

    response = agent_worker_assistant.invoke({
        'messages': [HumanMessage(content=pergunta)]
    }, config)

    return {
        'resposta': response['messages'][-1].content[0]['text'],
    }