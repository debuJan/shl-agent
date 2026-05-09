import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.models import ChatRequest, ChatResponse
from app.data_loader import load_catalog
from app.agent import SHLAgent

# ─────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("shl-agent")

# ─────────────────────────────────────────────
# Environment
# ─────────────────────────────────────────────
load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

if not ANTHROPIC_API_KEY:
    logger.warning("⚠️ No API key found. Running without LLM.")

# ─────────────────────────────────────────────
# App State
# ─────────────────────────────────────────────
class AppState:
    agent: SHLAgent = None

app_state = AppState()

# ─────────────────────────────────────────────
# Lifespan (startup / shutdown)
# ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        logger.info("[Startup] Loading SHL catalog...")
        catalog = load_catalog()

        if not catalog:
            raise RuntimeError("Catalog loaded but empty.")

        logger.info(f"[Startup] Loaded {len(catalog)} assessments")

        logger.info("[Startup] Initialising Agent...")
        app_state.agent = SHLAgent(catalog=catalog, client=None)

        logger.info("[Startup] Agent ready.")

    except Exception as e:
        logger.error(f"[Startup] Failed: {e}")
        import traceback
        traceback.print_exc()
        app_state.agent = None

    yield

    logger.info("[Shutdown] App shutting down.")

# ─────────────────────────────────────────────
# FastAPI App
# ─────────────────────────────────────────────
app = FastAPI(
    title="SHL Assessment Recommendation Agent",
    description="Conversational AI agent for recommending SHL assessments",
    version="1.0.0",
    lifespan=lifespan,
)

# ─────────────────────────────────────────────
# Middleware
# ─────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ⚠️ Restrict in production
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    # 🔒 Safety checks
    if app_state.agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")

    if not request.messages:
        raise HTTPException(status_code=400, detail="messages cannot be empty")

    if request.messages[-1].role != "user":
        raise HTTPException(status_code=400, detail="Last message must be from user")

    try:
        response = app_state.agent.chat(request.messages)

        # 🔥 STRICT VALIDATION (important for evaluation)
        if response.recommendations:
            if not (1 <= len(response.recommendations) <= 10):
                raise ValueError("Recommendations must be between 1 and 10")

        return response

    except Exception as e:
        logger.error(f"[Chat Error] {e}")
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )