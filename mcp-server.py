"""MCP server exposing a small demo employee directory and web search."""

import os

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

from database import (
    create_user as db_create_user,
    get_user as db_get_user,
    initialize_database,
    list_users as db_list_users,
    search_users as db_search_users,
    set_user_active as db_set_user_active,
    update_user as db_update_user,
)

_EMPLOYEES = (
    {
        "name": "Ada Okafor",
        "role": "Product Engineer",
        "department": "Engineering",
        "location": "Lagos",
        "years_at_company": 4,
    },
    {
        "name": "Chidi Bello",
        "role": "People Operations Partner",
        "department": "People",
        "location": "Abuja",
        "years_at_company": 6,
    },
    {
        "name": "Zara Mensah",
        "role": "Research Analyst",
        "department": "Research",
        "location": "Accra",
        "years_at_company": 2,
    },
)

mcp = FastMCP(
    name="mcp-demo",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("MCP_PORT", "24000")),
)


@mcp.tool()
def list_employees(department: str | None = None) -> dict:
    """Lister tous les employés fictifs, éventuellement par département.

    À utiliser quand la demande porte sur plusieurs employés ou sur toute
    l'équipe. Les données sont fictives. Le département ne tient pas compte
    des majuscules.
    """
    employees = list(_EMPLOYEES)
    if department:
        employees = [
            employee
            for employee in employees
            if employee["department"].casefold() == department.strip().casefold()
        ]
    return {"count": len(employees), "employees": employees, "sample_data": True}


@mcp.tool()
def get_employee_infos(name: str) -> dict:
    """Obtenir la fiche d'une seule personne à partir de son nom exact."""
    cleaned_name = name.strip()
    if not cleaned_name:
        return {"error": "Enter an employee name."}

    matches = [
        employee
        for employee in _EMPLOYEES
        if employee["name"].casefold() == cleaned_name.casefold()
    ]
    if not matches:
        return {
            "error": f"No demo employee named '{cleaned_name}' was found.",
            "available_names": [employee["name"] for employee in _EMPLOYEES],
            "sample_data": True,
        }
    return {**matches[0], "sample_data": True}


@mcp.tool()
def search_employees(query: str, department: str | None = None) -> dict:
    """Rechercher les employés par nom, poste, département ou ville.

    À utiliser quand la demande contient un critère de recherche. Les données
    sont fictives; le filtre de département ne tient pas compte des majuscules.
    """
    cleaned_query = query.strip().casefold()
    if not cleaned_query:
        return {"error": "Enter a name, role, department, or location to search."}

    matches = [
        employee
        for employee in _EMPLOYEES
        if cleaned_query
        in " ".join(
            (
                employee["name"],
                employee["role"],
                employee["department"],
                employee["location"],
            )
        ).casefold()
        and (
            not department
            or employee["department"].casefold() == department.strip().casefold()
        )
    ]
    return {"count": len(matches), "employees": matches, "sample_data": True}


@mcp.tool()
def list_users(include_inactive: bool = False, limit: int = 50) -> dict:
    """Lister les profils utilisateur de la base SQLite, jusqu'à 100 résultats."""
    return db_list_users(include_inactive=include_inactive, limit=limit)


@mcp.tool()
def search_users(query: str, include_inactive: bool = False) -> dict:
    """Chercher un utilisateur par nom, e-mail, rôle ou département."""
    return db_search_users(query=query, include_inactive=include_inactive)


@mcp.tool()
def get_user(user_id: int) -> dict:
    """Consulter un profil utilisateur à partir de son identifiant numérique."""
    return db_get_user(user_id=user_id)


@mcp.tool()
def create_user(
    full_name: str,
    email: str,
    role: str = "user",
    department: str | None = None,
) -> dict:
    """Créer un profil utilisateur; les mots de passe ne sont pas stockés."""
    return db_create_user(
        full_name=full_name,
        email=email,
        role=role,
        department=department,
    )


@mcp.tool()
def update_user(
    user_id: int,
    full_name: str | None = None,
    email: str | None = None,
    role: str | None = None,
    department: str | None = None,
) -> dict:
    """Modifier les champs fournis d'un profil utilisateur existant."""
    return db_update_user(
        user_id=user_id,
        full_name=full_name,
        email=email,
        role=role,
        department=department,
    )


@mcp.tool()
def set_user_active(user_id: int, is_active: bool) -> dict:
    """Activer ou désactiver un profil sans supprimer son historique."""
    return db_set_user_active(user_id=user_id, is_active=is_active)


@mcp.tool()
def search_web(query: str, max_results: int = 5) -> dict:
    """Search the web with Tavily and return up to 10 relevant results."""
    cleaned_query = query.strip()
    if not cleaned_query:
        return {"error": "Enter a search query."}
    if not 1 <= max_results <= 10:
        return {"error": "max_results must be between 1 and 10."}
    if not os.getenv("TAVILY_API_KEY"):
        return {
            "error": "Web search is unavailable. Add TAVILY_API_KEY to the project's .env file."
        }

    from langchain_tavily import TavilySearch

    search_client = TavilySearch(max_results=max_results)
    results = search_client.invoke({"query": cleaned_query})
    return {"query": cleaned_query, "results": results}


if __name__ == "__main__":
    initialize_database()
    mcp.run(transport="streamable-http")
