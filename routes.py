import base64
from functools import reduce
import os
import re

from fastapi.responses import JSONResponse
from requestPayloads import EditPayload
import subprocess

from hash import hash
from datetime import datetime
import frontmatter
from fastapi import  FastAPI, Form, Body, Request, Response, UploadFile, background, status, APIRouter
from typing import IO, Annotated, Any, Dict, List, Literal, Optional
import secrets
import logging
from responses import EditCardResponse
from shared_state import BLOGS_PATH, session_tokens, env

router = APIRouter()
logger = logging.getLogger("uvicorn")

@router.get("/login")
async def login(username: str, password: str, response: Response):
    with open("./password", "r") as file:
        saved_password, salt = file.read().split(" ")

    password_hashed, _ = hash(password, bytes.fromhex(salt))
    if saved_password == password_hashed or env.get("testing") == "true":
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

# Returns the public path for frontend to image
### Note cannot edit the image here, otherwise it will fall out of sync with cached images in the website
### as the image is cached when it is sent so it can be showen on reloads
async def save_img(img: UploadFile) -> str:
    path_to_images = dict(backend="blog-images", frontend="blog")

    path = f"./{path_to_images['backend']}/{img.filename}"
    print()
    with open(path, "w+b") as system_file:
        newContents = img.file.read()
        system_file.write(newContents)

    print("Image written...")
    return path.replace(path_to_images["backend"], path_to_images["frontend"])[1:]


@router.post("/edit-card", status_code = 200)
async def edit_card(payload: Annotated[EditPayload, Form()]):
    extensionless_path = f"{BLOGS_PATH}/{payload.blog_id}"
    wasMd = True
    
    if os.path.exists(extensionless_path + ".md"):
        blog_frontmatter = frontmatter.load(extensionless_path + ".md")
    elif os.path.exists(extensionless_path + ".mdx"):
        blog_frontmatter = frontmatter.load(extensionless_path + ".mdx")
        wasMd = False
    else:
        logger.error(f"Blog does not exist, id: {payload.blog_id}")
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    logger.info(f"blog: , {list(blog_frontmatter.keys())} {list(blog_frontmatter.values())}")
    logger.info(f"payload: {payload}")

    for key in ["title", "description", "tags"]:
        value = payload.__getattribute__(key)
        if value is not None:
            blog_frontmatter[key] = value

    logger.info(f"new blog: , {list(blog_frontmatter.keys())} {list(blog_frontmatter.values())}")

    blog_frontmatter["publishDate"] = datetime.now().strftime("%Y-%m-%d")

    if payload.thumbnail is not None:
        blog_frontmatter["img"]["path"] = await save_img(payload.thumbnail)
        logger.info("Enteredhere")
        if payload.thumbnail_alt is not None:
            logger.info("THUMBNAIL ALT: " + payload.thumbnail_alt)
            blog_frontmatter["img"]["alt"] = payload.thumbnail_alt

    text = frontmatter.dumps(blog_frontmatter)
    logger.info(f"About to dump this {text}")
    if wasMd:
        with open(extensionless_path + ".md", "w") as file:
            file.write(text)
    else: 
        with open(extensionless_path + ".mdx", "w") as file:
            file.write(text)

    logger.info(f"This is being returned {blog_frontmatter.to_dict()}")
    # TODO Might wan to validate and type this route this or nahhh
    return {"blog_id": payload.blog_id, **blog_frontmatter.to_dict(), }

# TODO for some reason not stopping here, debug it
def no_change_made(path: str, files: List[str]) -> bool:
    result = subprocess.run("git status -s".split(" "), cwd=path, stdout=subprocess.PIPE)

    stdout = result.stdout.decode()
    if stdout == "":
        return True

    exts = reduce(lambda regex, file: regex + "|" + file, files)
    regex = fr""".({exts})("|')?"""
    match = re.search(regex, result.stdout.decode())
    logger.info("Regex to check if change has been made: " + regex)
    logger.info("matched against: " + result.stdout.decode())
    return match is None

## perhaps would have been better to match the error against the commmands but whatever
def is_allowed_error(error: str) -> bool:
    allowed_patterns = [
        r"fatal: pathspec.*did not match any files",
        r"Identity added",
        re.compile("remote: Resolving deltas: 100%.*\nTo github.com:", re.MULTILINE)
    ]
    for allowed_pattern in allowed_patterns:
        matched = re.search(allowed_pattern, error)
        if matched:
            return True
    return False


def sh_run(commands: List[str], cwd: str) -> Annotated[bool, "Succeed"]:
    for command in commands:
        splitted = re.split(r"(?<!\\)\s", command)
        splitted = list(map(lambda word: word.replace("\\ ", " "), splitted))
        print("SPLIT COMMAND: ", splitted)
        result = subprocess.run(splitted, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.stderr and not is_allowed_error(str(result.stderr)) and command != "git push":
            logger.error(f"Failed line: '{command}', error '{str(result.stderr)}'")
            return False
        print("COMMAND: " + command)
        print("OUTPUT : " + result.stdout.decode())
        print("ERROR : " + result.stderr.decode())
    return True

# TOOD Test see next in readme
@router.post("/publish")
async def publish():
    commands = [
        "git add *md",
        "git add *mdx",
        r"git commit -m Aimik\ admin\ publishing\ commit",
        "ssh-add ../keys/blogs-publishing-key",
        "git pull --no-edit -X theirs",
        "git push",
    ]

    add_images_commands = [
        "git add *png",
        "git add *jpeg",
        "git add *jpg",
        "git add *webp",
        r"git commit -m Aimik\ admin\ publishing\ commit",
        "ssh-add ../keys/images-publishing-key",
        "git pull --no-edit -X theirs",
        "git push",
    ]

    if no_change_made("./blogs/", ["md", "mdx"]):
# TOOD Find out if this is the right status code
        return JSONResponse({"did_update": False})

    if not no_change_made("./blog-images/", ["png", "jpg", "jpeg", "webp"]):
        if not os.path.exists("./keys/images-publishing-key"):
            logger.error("./keys/images-publishing-key does not exist")
            return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

        success = sh_run(add_images_commands, "./blog-images/")
        if not success:
            return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        

    if not os.path.exists("./keys/blogs-publishing-key"):
        logger.error("./keys/blogs-publishing-key does not exist")
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    succeed = sh_run(commands, "./blogs/")

    if not succeed:
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return JSONResponse({"did_update": True})

