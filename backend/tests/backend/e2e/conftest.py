import pytest
import pytest_asyncio
import os
TEST_DB_URL = "sqlite+aiosqlite:///./test_e2e.db"
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["ENVIRONMENT"] = "test"

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.models.base import Base
import app.db.session
from app.models import entities, settings, base



# Create a test engine
test_engine = create_async_engine(TEST_DB_URL, echo=False)
TestSessionLocal = async_sessionmaker(bind=test_engine, expire_on_commit=False)

@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_test_db():
    # Setup test DB
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
        
    # Monkeypatch the application's DB session to use the test DB
    original_engine = app.db.session.engine
    original_sessionmaker = app.db.session.AsyncSessionLocal
    
    app.db.session.engine = test_engine
    app.db.session.AsyncSessionLocal = TestSessionLocal
    
    yield
    
    # Teardown
    app.db.session.engine = original_engine
    app.db.session.AsyncSessionLocal = original_sessionmaker
    
    # Drop test DB
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await test_engine.dispose()

    if os.path.exists("./test_e2e.db"):
        try:
            os.remove("./test_e2e.db")
        except PermissionError:
            pass

@pytest_asyncio.fixture
async def db_session():
    async with TestSessionLocal() as session:
        yield session
