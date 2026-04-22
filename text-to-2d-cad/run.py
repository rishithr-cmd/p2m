import uvicorn
from rich.console import Console

console = Console()

if __name__ == "__main__":
    console.print("[bold cyan]Text-to-2D-CAD server running at http://localhost:8000[/bold cyan]")
    uvicorn.run(
        "web.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=["web", "drawing", "geometry", "parser"]
    )
