from typing import Dict
import logging

logger = logging.getLogger("uvicorn")

session_tokens = []

WEBSITE_PATH = "./website-repo"
BLOGS_PATH = f"{WEBSITE_PATH}/src/content/blog"
BLOG_IMAGES_PATH = f"{WEBSITE_PATH}/public/blog"
KEYS_PATH = "./keys"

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
