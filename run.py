import os
import sys
from pathlib import Path

# Add backend directory to sys.path so 'app' is cleanly discoverable
backend_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(backend_dir))

if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    reload = os.getenv("APP_ENV", "development") == "development"

    print(f"🚀 Starting GenBI Backend Server at http://{host}:{port}")
    print(f"📖 Swagger Docs available at http://{host}:{port}/docs")
    print(f"🩺 Health check available at http://{host}:{port}/api/v1/health")

    uvicorn.run("backend_app__main:app", host=host, port=port, reload=reload)
