"""Run the real app on a free port with a throwaway database, for evals."""

import os
import socket
import tempfile
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def running_app() -> Iterator[str]:
    """Yield the base URL. Must be entered before anything imports app.main."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        os.environ["DATABASE_URL"] = f"sqlite:///{(Path(folder) / 'eval.db').as_posix()}"
        os.environ["JWT_SECRET"] = "local-eval-secret-that-is-never-deployed"
        os.environ["PUBLIC_BASE_URL"] = base
        os.environ |= {"API_PREFIX": "/api", "MCP_PATH": "/mcp", "MCP_INTERNAL_URL": ""}
        # Evals judge the models, so wait for one instead of falling back to Genie's simple mode.
        os.environ["LLM_QUEUE_SECONDS"] = "60"
        os.environ |= {"SIGNUPS_PER_HOUR": "10000", "EVAL_TOKENS_PER_HOUR": "10000"}

        import uvicorn

        server = uvicorn.Server(uvicorn.Config("app.main:app", port=port, log_level="error"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        deadline = time.monotonic() + 30
        while not server.started:
            if not thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("The app did not start.")
            time.sleep(0.05)
        try:
            yield base
        finally:
            server.should_exit = True
            thread.join(10)
