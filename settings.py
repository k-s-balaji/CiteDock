import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
CHROMA_DIR = os.getenv("CHROMA_DIR", "chroma_data")
API_URL = os.getenv("API_URL", "")

EMBED_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
TOP_K = 8
PER_PAPER = 6
BATCH = 5
EMBED_BATCH = 64
HISTORY_TURNS = 6
TYPING_DELAY = 0.012
