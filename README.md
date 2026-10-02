# MCP Demo

A small local demo of a LangChain agent calling tools exposed by a Model
Context Protocol (MCP) server over Streamable HTTP.

## What it includes

- `list_employees(department=None)`: list fictional sample employees, optionally
  filtered by department.
- `get_employee_infos(name)`: look up one fictional employee by name.
- `search_employees(query, department=None)`: find fictional employees by name,
  role, department, or location.
- `list_users`, `search_users`, and `get_user`: read profiles from SQLite.
- `create_user` and `update_user`: add or edit a profile.
- `set_user_active`: activate or deactivate a profile without deleting it.
- `search_web(query, max_results=5)`: search the web with Tavily, returning at
  most 10 results.
- `agent_graph.py`: interactive agent that discovers and calls the MCP tools.
- `main.py`: convenience launcher for either process.

The employee directory is hard-coded demo data. It is not connected to a real
company or HR system. The SQLite user database is created at `data/users.db`
and seeded on first startup with three clearly fictional sample profiles.
Newly created profiles persist across server restarts. This is a profile
directory demo, not an authentication system: it does not store passwords or
API keys.

## Setup

Requires Python 3.13 or newer and [uv](https://docs.astral.sh/uv/).

1. Install dependencies:

   ```powershell
   uv sync
   ```

2. Copy `.env.example` to `.env`, then set `OLLAMA_API_KEY` and
   `TAVILY_API_KEY`. Ollama Cloud uses the hosted API, so no local Ollama server
   or model download is needed.

3. Start the MCP server in one terminal:

   ```powershell
   uv run python main.py server
   ```

4. Start the agent in a second terminal:

   ```powershell
   uv run python main.py agent
   ```

The agent accepts natural-language questions. Use `/tools` to inspect the
discovered tools and `/exit` to quit. You can also run `uv run python
mcp-server.py` or `uv run python agent_graph.py` directly.

## Configuration

See `.env.example` for supported settings. The MCP server defaults to
`127.0.0.1:24000`; the agent calls Ollama Cloud through its OpenAI-compatible
API at `https://ollama.com/v1`. Override the model with `OLLAMA_MODEL` if
needed. The default is `gemma4:31b`; direct Cloud API model names omit the
`-cloud` suffix used by some Ollama CLI commands.
Set `DATABASE_PATH` to choose another SQLite file. The server binds to
localhost by default; configure authentication before exposing it to a network.
