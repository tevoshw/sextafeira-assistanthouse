from langchain.tools import tool
from langchain.agents import create_agent
from src.sextafeira.config.config import model_lite
from src.sextafeira.config.prompts import WORKER_ASSISTANT
from ddgs import DDGS
from ddgs.exceptions import DDGSException
import traceback


@tool
def pesquisar_web(consulta: str) -> str:
    """Pesquisa na internet e retorna os principais resultados com título, link e trecho.
    Use para fatos atuais, notícias, preços ou qualquer coisa que você não tenha certeza."""

    print(f'Função chamada pesquisar_web')
    print(f'Consulta: {consulta}')
    try:
        resultados = DDGS().text(consulta, max_results=2)
    except DDGSException as e:
        print(f"[busca] ERRO {type(e).__name__}: {e}", flush=True)
        traceback.print_exc()
        return [{"erro": f"Busca falhou: {type(e).__name__}: {e}"}]
        print(f'Erro exception')
        return f"A busca não retornou resultados para '{consulta}' ({e}). Tente outra formulação."

    if not resultados:
        print(f'erro sem resultados')
        return "Nenhum resultado encontrado."

    lista = []
    for r in resultados:
            lista.append({
                "titulo": r["title"],
                "link": r["href"],
                "trecho": r["body"],
            })

    print(lista)
    return lista

agent_worker_assistant = create_agent(
    model=model_lite,
    tools=[pesquisar_web],  
    system_prompt=WORKER_ASSISTANT,
)

