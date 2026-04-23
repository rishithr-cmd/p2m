import uvicorn
from pathlib import Path

try:
    from rich.console import Console
except Exception:
    Console = None

def main():
    base_dir = Path(__file__).resolve().parent
    reload_dirs = [str(base_dir / p) for p in ["web", "drawing", "geometry", "parser"]]

    try:
        if Console is not None:
            Console().print("[bold cyan]Text-to-2D-CAD server running at http://localhost:8000[/bold cyan]")
        else:
            print("Text-to-2D-CAD server running at http://localhost:8000")
    except Exception:
        # Fallback for environments where rich console detection is problematic.
        print("Text-to-2D-CAD server running at http://localhost:8000")

    uvicorn.run(
        "web.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=reload_dirs
    )


if __name__ == "__main__":
    main()
