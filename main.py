
import base64
from hash import hash
from fastapi import FastAPI, Form, Body, Response, status
from fastapi.middleware.cors import CORSMiddleware
import logging
import uvicorn
from typing import Dict, Annotated, List
import secrets
import os



log_level_name = os.getenv("LOG_LEVEL", "DEBUG").upper()
log_level = getattr(logging, log_level_name, logging.DEBUG)

# logging.basicConfig(
#     level=logging.DEBUG,
#     format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
#     force=True
# )

logger = logging.getLogger("uvicorn")
session_tokens: List[str] = []

### Only supports string values for now
def get_dot_env() -> Dict[str, str]:
    env: Dict[str, str] = {}
    with open(".env", "r") as file:
        for line in file.readlines():
            key, value = line.split("=", 1)
            try: 
                opening_quote_index = value.index('"')
                closing_quote_index = value[opening_quote_index+1:].index('"') + opening_quote_index+1
            except ValueError:
                logger.error("Opening or closing quotes missing")
                exit(1)
            print(opening_quote_index, closing_quote_index)
            formatted_value = value[opening_quote_index+1: closing_quote_index]
            env[key] = formatted_value
    return env

env = get_dot_env()
logger.debug(f"env: {env}")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[ "http://localhost:4321" ]
)

@app.get("/login")
async def login(username: str, password: str, response: Response):
    with open("./password", "r") as file:
        saved_password, salt = file.read().split(" ")

    password_hashed, _ = hash(password, bytes.fromhex(salt))
    if saved_password == password_hashed:
        session_token = secrets.token_urlsafe()
        session_tokens.append(session_token)
        print(session_tokens)
        logger.info(f"Authenticated, session token is: {session_token}")
        logger.debug("")
        return session_token
    else:
        response.status_code = status.HTTP_401_UNAUTHORIZED

@app.get("/verify", status_code = 200)
async def verify(session_token: str, response: Response):
    session_token = session_token.strip('"')
    for saved_token in session_tokens:
        if saved_token == session_token:
            return

    response.status_code = status.HTTP_401_UNAUTHORIZED
    return


# TODO figure image out and content out
# Perhaps when a person initialilly creates it moves him to another page, where he can add headings, paragraphs e.t.c then when he submits it's sent in a content list where each item is a paragraph, heading, image e.t.c
# This content list can be changed into a dictionary for edit
@app.post("/add", status_code = 200)
async def add(title: str, description: str, tags: List[str] = []):

    if session_token not in session_tokens:
        response.status_code = status.HTTP_403_FORBIDDEN
        return
        
    return
    
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        log_level="debug",
        reload=True,
    )

