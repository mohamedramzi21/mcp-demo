"""Convenience launcher for the demo's MCP server and agent."""

import argparse
import subprocess
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the MCP demo components.")
    parser.add_argument(
        "component",
        choices=("server", "agent"),
        help="Run the MCP server or the interactive agent.",
    )
    args = parser.parse_args()
    script = Path(__file__).with_name(
        "mcp-server.py" if args.component == "server" else "agent_graph.py"
    )
    raise SystemExit(subprocess.call([sys.executable, str(script)]))


if __name__ == "__main__":
    main()
