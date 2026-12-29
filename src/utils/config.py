import os

from dotenv import load_dotenv

from src.utils.io import PROJECT_ROOT

load_dotenv(PROJECT_ROOT / ".env")


def require_env(variable: str) -> str:
    """
    Returns the value of a variable from .env.
    Raises an error if it is missing or empty. The message shows the name, never the value.
    """
    value = os.getenv(variable)
    if not value:
        raise ValueError(f"Variable missing or empty in .env: {variable}")
    return value
