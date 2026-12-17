import logging


def console_log(data):
    logger = logging.getLogger("uvicorn.error")
    logger.info(f"DEBUG : {data}")
