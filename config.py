from pathlib import Path

ROOT = Path(__file__).parent
PLANS_DIR = ROOT / "plans"
RUNS_DIR = ROOT / "runs"
REPO_ROOT = ROOT.parent

OLLAMA_URL = "http://localhost:11434"
MODEL = "deepseek-coder:6.7b-instruct-q4_K_M"
NUM_CTX = 4096
TEMPERATURE = 0.1
TIMEOUT_SECONDS = 600

MAX_BACKUPS_PER_FILE = 5
MIN_LINE_RATIO = 0.5
MAX_FILE_LINES = 2000

PYTHON_EXTS = {".py"}
JS_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs"}
