import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.chat import router as chat_router
from app.sessions.store import InMemorySessionStore


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="POC Richform", lifespan=lifespan)
    app.state.store = InMemorySessionStore()
    origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(chat_router)
    return app


app = create_app()
