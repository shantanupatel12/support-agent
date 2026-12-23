"""Central settings. Everything can be overridden with environment variables."""
import os, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
KB_DIR = ROOT / "kb"
DATA = ROOT / "data"
OUTPUTS = ROOT / "outputs"
TRACES = ROOT / "traces"

# "openai" needs OPENAI_API_KEY; "offline" is deterministic and needs no network.
MODE = os.getenv("AGENT_MODE") or ("openai" if os.getenv("OPENAI_API_KEY") else "offline")
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
RETRIEVER = os.getenv("RETRIEVER", "baseline")  # baseline | hybrid
# Cosine scales differ per embedding backend, so each needs its own threshold.
THRESHOLD = float(os.getenv("RETRIEVAL_THRESHOLD", "0.30" if MODE == "openai" else "0.12"))
SENTIMENT_THRESHOLD = -0.5
WRITE_GATE = os.getenv("WRITE_GATE", "1") == "1"  # intent check before ticket edits
REFUND_CAP = 100.0
MAX_STEPS = 8
# USD per 1M tokens (check the provider's price page before quoting costs)
PRICE_IN, PRICE_OUT, PRICE_EMBED = 0.15, 0.60, 0.02
