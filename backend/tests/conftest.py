import os
import sys
import pytest

# Configure isolated test environment BEFORE importing app modules
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_resai_v2.db"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production-123456"
os.environ["ENABLE_SENTENCE_TRANSFORMERS"] = "false"  # Fast deterministic unit/API tests; benchmark tests real MiniLM separately
os.environ["GEMINI_API_KEY"] = ""

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from fastapi.testclient import TestClient
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    get_settings.cache_clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    db_file = os.path.join(BACKEND_DIR, "test_resai_v2.db")
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
        except OSError:
            pass


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
