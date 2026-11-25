
from fastapi import FastAPI
import logging
from typing import Dict



log_level_name = os.getenv("LOG_LEVEL", "DEBUG").upper()
log_level = getattr(logging, log_level_name, logging.DEBUG)

# logging.basicConfig(
#     level=logging.DEBUG,
#     format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
#     force=True
# )

logger = logging.getLogger("uvicorn")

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

@app.get("/login", status_code = 200)
async def verify_token():
    pass

