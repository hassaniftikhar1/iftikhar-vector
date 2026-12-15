"""Write local market credentials without exposing their values."""
import os
import re
import tempfile
from pathlib import Path

from dotenv import load_dotenv


def load_local_env(path=None):
    """Load private local settings without overriding shell-provided values."""
    location = Path(path) if path is not None else Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(dotenv_path=location, override=False, interpolate=False)


def validate_alpaca(key, secret):
    if not all(re.fullmatch(r"[A-Za-z0-9._-]{8,256}", value) for value in (key,secret)):
        raise ValueError("Invalid Alpaca credential format")


def save_alpaca(path, key, secret):
    validate_alpaca(key,secret)
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    values={"VECTOR_MODE":"live","VECTOR_PROVIDER":"alpaca",
            "ALPACA_API_KEY_ID":key,"ALPACA_API_SECRET_KEY":secret}
    existing=path.read_text().splitlines() if path.exists() else []
    lines=[line for line in existing if line.partition("=")[0].strip() not in values]
    lines.extend(f"{name}={value}" for name,value in values.items())
    fd,tmp=tempfile.mkstemp(prefix=".env-",dir=path.parent)
    try:
        with os.fdopen(fd,"w") as f:
            f.write("\n".join(lines)+"\n")
        os.chmod(tmp,0o600)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
