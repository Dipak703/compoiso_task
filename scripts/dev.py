"""Run the app locally: uv run python -m scripts.dev

On Windows, psycopg's async driver can't use the default Proactor event loop,
so the server runs on a selector loop instead. Linux hosts use plain uvicorn.
"""

import asyncio
import sys

import uvicorn


def main() -> None:
    config = uvicorn.Config("app.main:app", host="127.0.0.1", port=8000, log_level="info")
    server = uvicorn.Server(config)
    if sys.platform == "win32":
        asyncio.run(server.serve(), loop_factory=asyncio.SelectorEventLoop)
    else:
        asyncio.run(server.serve())


if __name__ == "__main__":
    main()
