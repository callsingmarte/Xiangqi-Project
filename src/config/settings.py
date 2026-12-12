import os
from pathlib import Path
from dotenv import load_dotenv

# Raíz del proyecto (dos niveles arriba de config/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / "config" / ".env")

class Settings:
    PIKAFISH_PATH: str = str(PROJECT_ROOT / os.getenv("PIKAFISH_PATH", "./engine/Pikafish/pikafishLinux").lstrip("./"))
    PIKAFISH_EVAL_FILE: str = str(PROJECT_ROOT / os.getenv("PIKAFISH_EVAL_FILE", "./engine/Pikafish/pikafish.nnue").lstrip("./"))
    PIKAFISH_THREADS: int = int(os.getenv("PIKAFISH_THREADS", "4"))
    PIKAFISH_HASH: int = int(os.getenv("PIKAFISH_HASH", "256"))
    PIKAFISH_MOVETIME: int = int(os.getenv("PIKAFISH_MOVETIME", "3000"))   