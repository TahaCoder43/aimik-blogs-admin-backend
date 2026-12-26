import base64
from functools import reduce
import os
import uuid
import re

from fastapi.responses import FileResponse, JSONResponse
from requestPayloads import AddPayload, EditPayload
import subprocess

from hash import hash
import hashlib
from datetime import datetime
import frontmatter
from fastapi import  Form, Body, Response, UploadFile, status, APIRouter
from typing import Annotated, List
import secrets
import logging
from shared_state import KEYS_PATH, BLOGS_PATH, BLOG_IMAGES_PATH, WEBSITE_PATH, session_tokens, env
from my_types.success import Success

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

# Verified using middleware
@router.get("/verify", status_code = 200)
async def verify():
    return


# So it initializes empty frontmatter and adds to it
# TODO now prepare the frontend for this
@router.post("/add", status_code = 200)
async def add(payload: Annotated[AddPayload, Form()]):
    filename = payload.blog_id
    filepath = f"{BLOGS_PATH}/{filename}.md"
    logger.info("Writing to: " + filepath)
    if os.path.exists(filepath):
        return Response(status_code=status.HTTP_409_CONFLICT)
    new_blog = frontmatter.loads("")
    new_blog["title"], new_blog["description"], new_blog["tags"] = \
        payload.title, payload.description, payload.tags

    new_blog["publishDate"] = datetime.now().strftime("%Y-%m-%d")

    if payload.thumbnail is not None:
        path = await save_img(payload.thumbnail)
        new_blog["img"] = {path: path}
        if payload.thumbnail_alt is not None:
            new_blog["img"]["alt"] = payload.thumbnail_alt

    frontmatter.dump(new_blog, filepath)


# Returns the public path for frontend to image
### Note cannot edit the image here, otherwise it will fall out of sync with cached images in the website
### as the image is cached when it is sent so it can be showen on reloads
async def save_img(img: UploadFile) -> str:
    path_to_images = dict(backend=BLOG_IMAGES_PATH, frontend="/blog")

    path = f"{path_to_images['backend']}/{img.filename}"
    print()
    with open(path, "w+b") as system_file:
        newContents = img.file.read()
        system_file.write(newContents)

    print("Image written...")
    return path.replace(path_to_images["backend"], path_to_images["frontend"])

# Returns blog frontmatter.Post
async def get_blog(id: str):
    extensionless_path = f"{BLOGS_PATH}/{id}"
    wasMd = True
    
    if os.path.exists(extensionless_path + ".md"):
        blog_frontmatter = frontmatter.load(extensionless_path + ".md")
    elif os.path.exists(extensionless_path + ".mdx"):
        blog_frontmatter = frontmatter.load(extensionless_path + ".mdx")
        wasMd = False
    else:
        return None, False
    return blog_frontmatter, wasMd

def dataImageToFile(dateImage: str) -> str:
    header, encoded = dateImage.split(",", 1)
    ext = header.split(";")[0].split("/")[1]
    data = base64.b64decode(encoded)
    filename = f"{hashlib.sha256(data).hexdigest()}.{ext}"
    filepath = {
        "backend": BLOG_IMAGES_PATH + "/" + filename,
        "frontend": f"/blog/{filename}" 
    }

    if os.path.exists(filepath["backend"]):
        return filepath["frontend"]

    with open(filepath["backend"], "wb") as file:
        file.write(data)
    return filepath["frontend"]


# TODO Creates new image every single time so even if content does not change, new image will be created, so how to account for this
# Perhaps you can create a hash from the image
async def process_images(content: str) -> str:
    image_matches = re.finditer(r'^<img alt="(.*?)" src="(data:image/jpeg;base64.*)">$', content, re.MULTILINE)
    for image_match in image_matches:
        alt, src = image_match.group(1), image_match.group(2)
        filepath = dataImageToFile(src)
        
        image_match.group(0)
        content = content.replace(image_match.group(0), f'<img alt="{alt}" src="{filepath}">')
    return content

async def save_blog(id: str, blog_frontmatter, wasMd: bool):
    extensionless_path = f"{BLOGS_PATH}/{id}"

    processed_content = await process_images(blog_frontmatter.content)
    blog_frontmatter.content = processed_content
    text: str = frontmatter.dumps(blog_frontmatter)
    print(text)
    # logger.info(f"About to dump this {text}")
    if wasMd:
        with open(extensionless_path + ".md", "w") as file:
            file.write(text)
    else: 
        with open(extensionless_path + ".mdx", "w") as file:
            file.write(text)

    logger.info("returning \n" + processed_content)
    return processed_content


@router.post("/edit-card", status_code = 200)
async def edit_card(payload: Annotated[EditPayload, Form()]):
    blog_frontmatter, wasMd = await get_blog(payload.blog_id)
    if blog_frontmatter is None:
        logger.error(f"Blog does not exist, id: {payload.blog_id}")
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


    logger.info(f"blog: , {list(blog_frontmatter.keys())} {list(blog_frontmatter.values())}")
    logger.info(f"payload: {payload}")

    for key in ["title", "description", "tags"]:
        value = payload.__getattribute__(key)
        if value is not None:
            blog_frontmatter[key] = value

    logger.info(f"new blog: , {list(blog_frontmatter.keys())} {list(blog_frontmatter.values())}")

    blog_frontmatter["publishDate"] = datetime.now().strftime("%Y-%m-%d").strip("'")

    if payload.thumbnail is not None:
        blog_frontmatter["img"]["path"] = await save_img(payload.thumbnail)
        logger.info("Enteredhere")
        if payload.thumbnail_alt is not None:
            logger.info("THUMBNAIL ALT: " + payload.thumbnail_alt)
            blog_frontmatter["img"]["alt"] = payload.thumbnail_alt


    logger.info(f"This iss being returned {blog_frontmatter.to_dict()}")
    await save_blog(payload.blog_id, blog_frontmatter, wasMd)
    # TODO Might wan to validate and type this route this or nahhh
    return {"blog_id": payload.blog_id, **blog_frontmatter.to_dict(), }



@router.post("/edit-content")
async def edit_content(blog_id: str, content: Annotated[str, Body()]):
    blog_frontmatter, wasMd = await get_blog(blog_id)
    if blog_frontmatter is None:
        logger.error(f"Blog does not exist, id: {id}")
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    blog_frontmatter.content = content
    blog_frontmatter["publishDate"] = datetime.now().strftime("%Y-%m-%d")
    return JSONResponse(await save_blog(blog_id, blog_frontmatter, wasMd))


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

# TOOD See if the changes actually appear on render
@router.post("/publish")
async def publish():
    commands = [
        "git add *md",
        "git add *mdx",
        r"git commit -m Aimik\ admin\ publishing\ commit",
        "ssh-add ../../../../keys/blogs-publishing-key",
        "git pull --no-edit -X theirs",
        "git push",
    ]

    add_images_commands = [
        "git add *png",
        "git add *jpeg",
        "git add *jpg",
        "git add *webp",
        r"git commit -m Aimik\ admin\ publishing\ commit",
        "ssh-add ../../../keys/blogs-publishing-key",
        "git pull --no-edit -X theirs",
        "git push",
    ]

    sync_frontend_commands = [
        "ssh-add ../keys/website-key",
        "git pull",
        "git add public/blog src/content/blog",
        r"git commit -m Updated\ submodules\ in\ admin",
        "git push",
    ]

    if no_change_made(BLOGS_PATH, ["md", "mdx"]):
# TOOD Find out if this is the right status code
        return JSONResponse({"did_update": False})

    if not no_change_made(BLOG_IMAGES_PATH, ["png", "jpg", "jpeg", "webp"]):
        if not os.path.exists(f"{KEYS_PATH}/images-publishing-key"):
            logger.error(f"{KEYS_PATH}/images-publishing-key does not exist")
            return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

        success = sh_run(add_images_commands, BLOG_IMAGES_PATH)
        if not success:
            return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        

    if not os.path.exists(f"{KEYS_PATH}/blogs-publishing-key"):
        logger.error(f"{KEYS_PATH}/blogs-publishing-key does not exist")
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    succeed = sh_run(commands, BLOGS_PATH)
    if not succeed:
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


    # TODO Add key and push, as this is just pulling. Also between push and pull update the submodule commits in website-repo

    success = sh_run(sync_frontend_commands, WEBSITE_PATH)
    if not succeed:
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


    return JSONResponse({"did_update": True})

@router.get("/not-published-image")
async def access_not_published_image(name: str):
    path = BLOG_IMAGES_PATH + "/" + name
    return FileResponse(path)

    


