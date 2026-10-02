"""Interactive LangChain agent connected to the local MCP demo server."""

import asyncio
import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI

load_dotenv()


async def main() -> None:
    server_url = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:24000/mcp")
    model_name = os.getenv("OLLAMA_MODEL", "gemma4:31b")
    ollama_api_key = os.getenv("OLLAMA_API_KEY")
    if not ollama_api_key:
        raise SystemExit("OLLAMA_API_KEY is missing from the project's .env file.")
    client = MultiServerMCPClient(
        {
            "demo": {
                "transport": "streamable_http",
                "url": server_url,
            }
        }
    )

    try:
        tools = await client.get_tools()
    except Exception as exc:
        raise SystemExit(
            f"Could not connect to the MCP server at {server_url}. "
            "Start it in another terminal with `uv run python mcp-server.py`. "
            f"Details: {exc}"
        ) from exc

    if not tools:
        raise SystemExit(f"The MCP server at {server_url} did not provide any tools.")

    try:
        model = ChatOpenAI(
            model=model_name,
            base_url="https://ollama.com/v1",
            api_key=ollama_api_key,
            temperature=0,
        )
    except Exception as exc:
        raise SystemExit(
            f"Could not initialize the Ollama Cloud model '{model_name}'. "
            f"Check OLLAMA_API_KEY and OLLAMA_MODEL. Details: {exc}"
        ) from exc

    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=(
            "Tu es l'assistant du projet MCP Demo et tu réponds en français. "
            "Pour une demande sur tous les employés ou plusieurs employés, "
            "appelle list_employees. Pour retrouver des employés selon un "
            "poste, un lieu ou un critère, appelle search_employees. Appelle "
            "get_employee_infos uniquement quand l'utilisateur demande la fiche "
            "d'une personne et fournit son nom. Ne passe jamais la phrase entière "
            "de l'utilisateur comme nom. Ces fiches sont fictives : précise-le. "
            "Pour les comptes enregistrés en base, utilise list_users, search_users "
            "ou get_user en lecture, create_user pour ajouter, et update_user pour "
            "modifier. Avant de désactiver un compte avec set_user_active, demande "
            "une confirmation explicite. Ne demande ni ne stocke de mot de passe "
            "ou de clé secrète. "
            "Si un outil renvoie une erreur, explique-la sans inventer de résultat."
        ),
    )

    print(
        f"Connected to {server_url} ({len(tools)} tools; "
        f"Ollama Cloud model: {model_name})."
    )
    print("Commands: /tools lists available tools, /exit quits.")
    while True:
        try:
            user_query = await asyncio.to_thread(input, "\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return

        user_query = user_query.strip()
        if user_query.casefold() in {"/exit", "exit", "quit"}:
            print("Goodbye.")
            return
        if user_query == "/tools":
            for tool in tools:
                print(f"- {tool.name}: {tool.description}")
            continue
        if not user_query:
            continue

        try:
            response = await agent.ainvoke(
                {"messages": [HumanMessage(content=user_query)]}
            )
            print(f"\nAssistant: {response['messages'][-1].content}")
        except Exception as exc:
            print(f"\nRequest failed: {exc}")


if __name__ == "__main__":
    asyncio.run(main())
