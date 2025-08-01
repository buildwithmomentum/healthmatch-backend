from typing import Annotated
from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from sqlalchemy.exc import SQLAlchemyError
from app.utils.config import settings
import logging

logger = logging.getLogger(__name__)

engine = create_engine(
    settings.DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class DatabaseSession:
    """Enhanced database session with fallback capabilities"""
    
    def __init__(self, session: Session):
        self._session = session
        self._fallback_active = False
    
    def __getattr__(self, name):
        """Delegate all other attributes to the underlying session"""
        return getattr(self._session, name)
    
    def fallback(self):
        """Activate fallback mode for database operations"""
        self._fallback_active = True
        logger.warning("Database fallback mode activated")
        try:
            self._session.rollback()
        except Exception as e:
            logger.error(f"Error during session rollback: {e}")
    
    def is_fallback_active(self) -> bool:
        """Check if fallback mode is active"""
        return self._fallback_active
    
    def execute_with_fallback(self, operation, *args, **kwargs):
        """Execute database operation with automatic fallback on error"""
        try:
            if self._fallback_active:
                logger.warning("Skipping database operation due to active fallback mode")
                return None
            return operation(*args, **kwargs)
        except SQLAlchemyError as e:
            logger.error(f"Database operation failed: {e}")
            self.fallback()
            return None
        except Exception as e:
            logger.error(f"Unexpected error in database operation: {e}")
            self.fallback()
            return None

def get_db():
    db = SessionLocal()
    try:
        yield DatabaseSession(db)
    finally:
        db.close()
        
DbSession = Annotated[DatabaseSession, Depends(get_db)]