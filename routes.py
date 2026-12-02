import base64
import os
from requestPayloads import EditPayload

from hash import hash
from fastapi import  FastAPI, Form, Body, Request, Response, UploadFile, status, APIRouter
from typing import IO, Annotated, Any, Dict, List, Literal, Optional
import secrets
import logging
from shared_state import BLOGS_PATH, session_tokens

router = APIRouter()
logger = logging.getLogger("uvicorn")

@router.get("/login")
async def login(username: str, password: str, response: Response, request: Request):
    with open("./password", "r") as file:
        saved_password, salt = file.read().split(" ")

    password_hashed, _ = hash(password, bytes.fromhex(salt))
    if saved_password == password_hashed:
        session_token = secrets.token_urlsafe()
        session_tokens.append(session_token)
        logger.info(f"Authenticated, session token is: {session_token}")
        logger.debug("")
        return session_token
    else:
        response.status_code = status.HTTP_401_UNAUTHORIZED

@router.get("/verify", status_code = 200)
async def verify():
    return


# TODO figure image out and content out
# Perhaps when a person initialilly creates it moves him to another page, where he can add headings, paragraphs e.t.c then when he submits it's sent in a content list where each item is a paragraph, heading, image e.t.c
# This content list can be changed into a dictionary for edit
@router.post("/add", status_code = 200)
async def add(title: str,  description: str, tags: List[str] = []):

    return

### takes the metadata and makes a dictoinary out of it with an extra key `content_` for content
### returns None if there is invalid file
Stage = Literal["start", "metadata", "content"]
def md_file_to_dict(contents: IO[Any] | str, starting_stage: Stage = "start") -> Optional[Dict[str, Dict | str]]:
    stage: Stage = starting_stage
    lastAddedKey = ""
    nested_keys: List[str] = []

    if isinstance(contents,  str):
        lines = contents.splitlines(keepends=True)
        logger.info(f"Processing: {lines}")
    else:
        lines = contents.readlines()

    output: Dict[str, str] = {}
    for line in lines:
        print(stage, ":", line)
        if line == "---\n" and stage == "start":
            stage = "metadata"
        elif stage == "metadata" and line == "---\n":
            stage = "content"
        elif stage == "metadata" and line[:4] == "    ":
            output[lastAddedKey] += line[4:]
        elif stage == "metadata":
            try:
                logger.info(f"line: {line.split(': ', 1)}")
                key, value = line.split(": ", 1)
            except ValueError:
                ## TODO This is occuring on mdx files with products
                return None
            lastAddedKey = key
            if value == "\n":
                nested_keys.append(key)
            output[key] = value[:-1] ## Removing newline
        elif stage == "content":
            content = output.get("content_")
            if content is None:
                content = line
            else:
                content += line

    logger.info(f"Output before nesting: {output}")
    nested_output: Dict[str, Dict | str] = output
    logger.info(f"nested_fields is {nested_keys}")
    for nested_key in nested_keys:
        object_as_string = output[nested_key]
        converted_object = md_file_to_dict(object_as_string, "metadata")
        if converted_object is None:
            return None
        nested_output[nested_key] = converted_object

    return nested_output


@router.post("/edit-card", status_code = 200)
async def edit(payload: Annotated[EditPayload, Form()]):
    extensionless_path = f"{BLOGS_PATH}/{payload.blog_id}"
    
    ## TODO Begin the editing phase
    if os.path.exists(extensionless_path + ".md"):
        with open(extensionless_path + ".md", "r+") as md_file:
            file_as_dict = md_file_to_dict(md_file)
    elif os.path.exists(extensionless_path + ".mdx"):
        with open(extensionless_path + ".mdx", "r+") as md_file:
            file_as_dict = md_file_to_dict(md_file)
    else:
        logger.error(f"Blog does not exist, id: {payload.blog_id}")
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    ## TODO now update the blog file and post it to update to github, and then make the website sync with it

    logger.info(f"blog currently as a dictionary, {file_as_dict}")
        
    return
