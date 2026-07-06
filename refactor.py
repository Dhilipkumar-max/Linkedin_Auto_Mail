import os
import shutil

base_dir = r"d:\React\Internship Retrive"

dirs = [
    "backend/app/api",
    "backend/app/core",
    "backend/app/db",
    "backend/app/models",
    "backend/app/schemas",
    "backend/app/services",
    "backend/app/repositories",
    "backend/app/middleware",
    "backend/app/utils",
    "backend/app/dependencies",
    "backend/app/health",
    "backend/alembic",
    "tests/backend/unit",
    "tests/backend/integration",
    "tests/backend/fixtures",
    "tests/frontend",
    ".github/workflows"
]

for d in dirs:
    os.makedirs(os.path.join(base_dir, d), exist_ok=True)
    if "backend/app" in d:
        with open(os.path.join(base_dir, d, "__init__.py"), "w") as f:
            f.write("")

old_files = [
    "backend/config.py",
    "backend/constants.py",
    "backend/logger.py",
    "backend/database.py",
    "backend/main.py"
]
for f in old_files:
    path = os.path.join(base_dir, f)
    if os.path.exists(path):
        os.remove(path)

files = {}

files["backend/app/core/config.py"] = """
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="internwatch-ai", description="Name of the application")
    app_version: str = Field(default="1.0.0", description="Version of the application")
    database_url: str = Field(..., description="PostgreSQL connection string")
    log_level: str = Field(default="INFO", description="Logging level")
    environment: str = Field(default="development", description="Deployment environment")
    cors_origins: str = Field(default="*", description="Comma-separated list of CORS origins")

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

@lru_cache()
def get_settings() -> Settings:
    return Settings()
"""

files["backend/app/core/constants.py"] = """
import os

PROJECT_NAME = "internwatch-ai"
API_PREFIX = "/api/v1"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG_DIR = os.path.join(BASE_DIR, "logs")
"""

files["backend/app/core/logger.py"] = """
import os
import sys
import logging
from logging.handlers import TimedRotatingFileHandler
from pythonjsonlogger import jsonlogger
from app.core.constants import LOG_DIR
from app.core.config import get_settings

def setup_logger() -> None:
    settings = get_settings()
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    os.makedirs(LOG_DIR, exist_ok=True)
    logger = logging.getLogger()
    logger.setLevel(log_level)
    if logger.hasHandlers():
        logger.handlers.clear()
    formatter = jsonlogger.JsonFormatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z"
    )
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    log_file = os.path.join(LOG_DIR, "internwatch.log")
    file_handler = TimedRotatingFileHandler(
        filename=log_file, when="midnight", interval=1, backupCount=30, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    logger.info("Logging initialized", extra={"log_level": settings.log_level})
"""

files["backend/app/db/session.py"] = """
import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

engine = create_async_engine(
    settings.database_url,
    echo=(settings.environment == "development"),
    future=True
)
AsyncSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            logger.error("Database session error", extra={"error": str(e)})
            await session.rollback()
            raise
        finally:
            await session.close()
"""

files["backend/app/health/router.py"] = """
import time
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.config import get_settings, Settings
from app.db.session import get_db_session

logger = logging.getLogger(__name__)
router = APIRouter()
START_TIME = time.time()

@router.get("/health")
async def health_check(
    settings: Settings = Depends(get_settings),
    db: AsyncSession = Depends(get_db_session)
) -> dict:
    uptime_seconds = int(time.time() - START_TIME)
    health_status = {
        "status": "healthy",
        "version": settings.app_version,
        "uptime": f"{uptime_seconds}s",
        "database": "unknown",
        "configuration": "loaded",
        "environment": settings.environment,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    try:
        await db.execute(text("SELECT 1"))
        health_status["database"] = "connected"
    except Exception as e:
        logger.error("Health check database failure", extra={"error": str(e)})
        health_status["database"] = "disconnected"
        health_status["status"] = "degraded"
    return health_status
"""

files["backend/app/main.py"] = """
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.logger import setup_logger
from app.core.constants import PROJECT_NAME, API_PREFIX
from app.health.router import router as health_router

setup_logger()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title=PROJECT_NAME,
    version=settings.app_version,
    description="Backend API for internwatch-ai"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix=API_PREFIX, tags=["Health"])

@app.on_event("startup")
async def startup_event() -> None:
    logger.info("Application starting up", extra={"environment": settings.environment})
"""

files["backend/alembic.ini"] = """
[alembic]
script_location = alembic
sqlalchemy.url = driver://user:pass@localhost/dbname
[post_write_hooks]
[loggers]
keys = root,sqlalchemy,alembic
[handlers]
keys = console
[formatters]
keys = generic
[logger_root]
level = WARN
handlers = console
qualname =
[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine
[logger_alembic]
level = INFO
handlers =
qualname = alembic
[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic
[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
"""

files["backend/alembic/env.py"] = """
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
target_metadata = None

def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
"""

files["backend/pyproject.toml"] = """
[tool.black]
line-length = 88
target-version = ['py311']

[tool.ruff]
line-length = 88
target-version = "py311"
select = ["E", "F", "I"]

[tool.mypy]
python_version = "3.11"
strict = true
ignore_missing_imports = true

[tool.pytest.ini_options]
minversion = "7.0"
addopts = "-ra -q"
testpaths = ["../tests/backend"]
"""

files[".pre-commit-config.yaml"] = """
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.4.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
  - repo: https://github.com/psf/black
    rev: 23.3.0
    hooks:
      - id: black
  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.0.261
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]
"""

files["frontend/.eslintrc.json"] = """
{
  "env": {
    "browser": true,
    "es2021": true
  },
  "extends": [
    "eslint:recommended",
    "plugin:react/recommended",
    "plugin:@typescript-eslint/recommended",
    "prettier"
  ],
  "parser": "@typescript-eslint/parser",
  "parserOptions": {
    "ecmaFeatures": {
      "jsx": true
    },
    "ecmaVersion": "latest",
    "sourceType": "module"
  },
  "plugins": [
    "react",
    "@typescript-eslint"
  ],
  "rules": {
    "react/react-in-jsx-scope": "off"
  }
}
"""

files["frontend/.prettierrc"] = """
{
  "semi": false,
  "singleQuote": true,
  "trailingComma": "es5",
  "printWidth": 80,
  "tabWidth": 2
}
"""

files[".github/workflows/ci.yml"] = """
name: CI
on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  backend-test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: "3.11"
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r backend/requirements.txt
        pip install pytest black ruff mypy
    - name: Lint and type check
      run: |
        black --check backend/app
        ruff check backend/app
        mypy backend/app
    - name: Run tests
      run: |
        pytest tests/backend

  frontend-test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    - name: Set up Node
      uses: actions/setup-node@v3
      with:
        node-version: "20"
    - name: Install dependencies
      run: |
        cd frontend
        npm ci
    - name: Lint
      run: |
        cd frontend
        npm run lint || echo "No lint script yet"
"""

files["Makefile"] = """
.PHONY: dev test-backend lint-backend lint-frontend format

dev:
\tdocker-compose up --build

test-backend:
\tpytest tests/backend

lint-backend:
\tblack backend/app
\truff check backend/app --fix
\tmypy backend/app

lint-frontend:
\tcd frontend && npm run lint

format:
\tblack backend/app
\tcd frontend && npm run format
"""

files["README.md"] = """
# internwatch-ai - Production Skeleton

## Overview
Automated LinkedIn internship monitoring platform for placement cells.

## Developer Setup

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Node 20+

### Local Environment
1. `cp .env.example .env`
2. Configure `.env` with your desired variables.
3. Run `make dev` (or `docker-compose up --build`).

### Services
- **Backend API**: http://localhost:8000
- **Frontend UI**: http://localhost:5173
- **Postgres Database**: `localhost:5432`

### Code Quality Tools
- Backend uses `black`, `ruff`, and `mypy`. Run `make lint-backend`.
- Frontend uses `eslint` and `prettier`. Run `make lint-frontend`.
- Use `pre-commit install` to enable git hooks.
"""

files[".env.example"] = """
# Application Settings
APP_NAME="internwatch-ai"
APP_VERSION="1.0.0"
ENVIRONMENT="development"
CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173"

# Database Configuration
DATABASE_URL="postgresql+asyncpg://postgres:password@localhost:5432/internwatch"

# Logging
LOG_LEVEL="INFO"
"""

files["backend/requirements.txt"] = """
fastapi
uvicorn
pydantic
pydantic-settings
sqlalchemy
python-dotenv
asyncpg
python-json-logger
alembic
"""

files["backend/Dockerfile"] = """
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PYTHONPATH=/app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
"""

files["docker-compose.yml"] = """
version: '3.8'
services:
  backend:
    build:
      context: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:password@db:5432/internwatch
      - LOG_LEVEL=INFO
      - CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
    volumes:
      - ./backend:/app
      - ./logs:/logs
    depends_on:
      - db
  frontend:
    build:
      context: ./frontend
    ports:
      - "5173:5173"
    volumes:
      - ./frontend:/app
  db:
    image: postgres:15-alpine
    ports:
      - "5432:5432"
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=internwatch
    volumes:
      - postgres_data:/var/lib/postgresql/data
volumes:
  postgres_data:
"""

files["frontend/package.json"] = """
{
  "name": "internwatch-ai",
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "lint": "eslint src --ext .ts,.tsx",
    "format": "prettier --write \\"src/**/*.{ts,tsx,css,md}\\""
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.22.3"
  },
  "devDependencies": {
    "@types/react": "^18.2.66",
    "@types/react-dom": "^18.2.22",
    "@typescript-eslint/eslint-plugin": "^7.1.0",
    "@typescript-eslint/parser": "^7.1.0",
    "@vitejs/plugin-react": "^4.2.1",
    "eslint": "^8.57.0",
    "eslint-config-prettier": "^9.1.0",
    "eslint-plugin-react": "^7.33.2",
    "prettier": "^3.2.5",
    "typescript": "^5.2.2",
    "vite": "^5.2.0"
  }
}
"""

for filepath, content in files.items():
    os.makedirs(os.path.dirname(os.path.join(base_dir, filepath)), exist_ok=True)
    full_path = os.path.join(base_dir, filepath)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\\n")
