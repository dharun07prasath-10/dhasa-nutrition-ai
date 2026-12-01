import os
from pathlib import Path
from pydantic import BaseModel
from dotenv import load_dotenv

# Search for .env in current dir, backend dir, and root workspace dir
current_dir = Path(__file__).resolve().parent
backend_dir = current_dir.parent
root_dir = backend_dir.parent

load_dotenv(backend_dir / ".env")
load_dotenv(root_dir / ".env")
load_dotenv()


def _normalize_db_url(raw_url: str) -> str:
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql://", 1)
    return raw_url


class Settings(BaseModel):
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "DHASA AI — Food Nutrition & AI Assistant")
    VERSION: str = "3.0.0"
    API_V1_STR: str = "/api"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "ai-fitness-secret-key-super-secure-token-2026")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    DATABASE_URL: str = _normalize_db_url(os.getenv("DATABASE_URL", "sqlite:///./food_fitness.db"))
    HUGGINGFACE_API_KEY: str = os.getenv("HUGGINGFACE_API_KEY", "")
    HF_VISION_MODEL: str = os.getenv("HF_VISION_MODEL", "google/vit-base-patch16-224")
    HF_CHAT_MODEL: str = os.getenv("HF_CHAT_MODEL", "Qwen/Qwen2.5-7B-Instruct")
    HF_VLM_MODEL: str = os.getenv("HF_VLM_MODEL", "Qwen/Qwen2.5-VL-7B-Instruct")
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "admin@dhasa.ai")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "DhasaAdmin@2026")
    ADMIN_NAME: str = os.getenv("ADMIN_NAME", "DHASA Administrator")


settings = Settings()
