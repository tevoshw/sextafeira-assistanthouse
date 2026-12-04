from fastapi import APIRouter
from src.sextafeira.sextafeira_agents.orquestrator.agent import agente_orquestrador
from langchain.messages import HumanMessage

router = APIRouter()

@router.post('/orquestrador')
def orquestrador(pergunta: str):


    config = {'configurable': {'thread_id': 'teste'}}

    response = agente_orquestrador.invoke({
        'messages': [
            HumanMessage(pergunta)
        ]
    }, config)

    response = response['messages'][-1].content[0]['text']

    return {
        'resposta': response,
    }

