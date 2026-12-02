
import os
import logging
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Request, Response, status
from typing import Dict
from routes import router
from shared_state import session_tokens, env


log_level_name = os.getenv("LOG_LEVEL", "DEBUG").upper()
log_level = getattr(logging, log_level_name, logging.DEBUG)

logger = logging.getLogger("uvicorn")
# logging.basicConfig(
#     level=logging.DEBUG,
#     format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
#     force=True
# )

app = FastAPI()

app.include_router(router)

if env.get("testing") != "true":
    @app.middleware("http")
    async def verify_session_token(request: Request, call_next):
        SAFE_PATHS = ["/login", "/docs", "/openapi.json"]
        if request.url.path in SAFE_PATHS:
            response = await call_next(request)
            return response

        try:
            session_token = request.query_params['session_token'].strip('"')
        except KeyError:
            return Response("Provide session_token", status_code=status.HTTP_401_UNAUTHORIZED)
        logger.info(f"session_tokens: {session_tokens}")

        if session_token in session_tokens:
            response = await call_next(request)
            return response

        return Response("Invalid session token", status_code=status.HTTP_401_UNAUTHORIZED)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[ "http://localhost:4321" ]
)

