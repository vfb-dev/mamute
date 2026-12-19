import argparse
from pathlib import Path

import uvicorn


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Mamute's backend with auto-reload.")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000).")
    args = parser.parse_args()
    backend_dir = Path(__file__).resolve().parent

    uvicorn.run(
        "main:app",
        port=args.port,
        env_file=backend_dir / ".env",
        reload=True,
        reload_dirs=[str(backend_dir)],
    )
