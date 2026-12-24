"""Database configuration."""
from config.settings import DB_PATH

DATABASE_URL = f"sqlite:///{DB_PATH}"
POOL_SIZE = 5
ECHO_SQL = False
