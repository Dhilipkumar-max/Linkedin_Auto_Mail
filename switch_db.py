import os

base_dir = r"d:\React\Internship Retrive"

# 1. Update .env.example
env_path = os.path.join(base_dir, ".env.example")
with open(env_path, "r", encoding="utf-8") as f:
    env_content = f.read()
env_content = env_content.replace(
    'DATABASE_URL="postgresql+asyncpg://postgres:password@localhost:5432/internwatch"',
    'DATABASE_URL="sqlite+aiosqlite:///../database/internwatch.db"'
)
with open(env_path, "w", encoding="utf-8") as f:
    f.write(env_content)

# 2. Update docker-compose.yml
dc_path = os.path.join(base_dir, "docker-compose.yml")
dc_content = """version: '3.8'
services:
  backend:
    build:
      context: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=sqlite+aiosqlite:////database/internwatch.db
      - LOG_LEVEL=INFO
      - CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
    volumes:
      - ./backend:/app
      - ./logs:/logs
      - ./database:/database
  frontend:
    build:
      context: ./frontend
    ports:
      - "5173:5173"
    volumes:
      - ./frontend:/app
"""
with open(dc_path, "w", encoding="utf-8") as f:
    f.write(dc_content)

# 3. Update backend/app/models/base.py
base_path = os.path.join(base_dir, "backend/app/models/base.py")
base_content = """import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy import DateTime, Uuid

Base = declarative_base()

class UUIDMixin:
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4, index=True)

class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None, index=True)
"""
with open(base_path, "w", encoding="utf-8") as f:
    f.write(base_content)

# 4. Update backend/alembic/env.py
env_py_path = os.path.join(base_dir, "backend/alembic/env.py")
with open(env_py_path, "r", encoding="utf-8") as f:
    alembic_env = f.read()

alembic_env = alembic_env.replace(
    "context.configure(connection=connection, target_metadata=target_metadata)",
    "context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)"
)
with open(env_py_path, "w", encoding="utf-8") as f:
    f.write(alembic_env)

# 5. Update README.md
readme_path = os.path.join(base_dir, "README.md")
with open(readme_path, "r", encoding="utf-8") as f:
    readme = f.read()
readme = readme.replace("- **Postgres Database**: `localhost:5432`", "- **SQLite Database**: `database/internwatch.db`")
with open(readme_path, "w", encoding="utf-8") as f:
    f.write(readme)

# 6. Update config.py
config_path = os.path.join(base_dir, "backend/app/core/config.py")
with open(config_path, "r", encoding="utf-8") as f:
    config_content = f.read()
config_content = config_content.replace('description="PostgreSQL connection string"', 'description="Database connection string (SQLite for dev, MySQL for prod)"')
with open(config_path, "w", encoding="utf-8") as f:
    f.write(config_content)

# 7. Update requirements.txt
req_path = os.path.join(base_dir, "backend/requirements.txt")
with open(req_path, "r", encoding="utf-8") as f:
    reqs = f.read()
reqs = reqs.replace("asyncpg\\n", "")
if "aiosqlite" not in reqs:
    reqs += "aiosqlite\\n"
with open(req_path, "w", encoding="utf-8") as f:
    f.write(reqs)
