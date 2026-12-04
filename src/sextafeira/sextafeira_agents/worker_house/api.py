from src.sextafeira.sextafeira_agents.worker_house.agent import agent_worker_house
from langchain.messages import HumanMessage
from fastapi import APIRouter

router = APIRouter()

@router.post('/worker_house')
def worker_house(pergunta: str):
    config = {'configurable': {'thread_id': 'teste'}}

    response = agent_worker_house.invoke({
        'messages': [HumanMessage(content=pergunta)]
    }, config)

    passos = []
    for m in response['messages']:
        passo = {'tipo': type(m).__name__, 'conteudo': m.content}
        if getattr(m, 'tool_calls', None):
            passo['chamadas'] = m.tool_calls  
        passos.append(passo)

    print(f'Como o worker_house exec as tools: {passos}')

    return {
        'resposta': response['messages'][-1].content[0]['text'],
        'passos': passos,
    }