"""Stable Windows and ASGI entry point."""
import uvicorn
from Lab.Backend.api import create_app

app = create_app()

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8742, access_log=False)
