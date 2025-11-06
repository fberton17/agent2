from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional
from app.config import settings

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    phone_number = Column(String, unique=True, index=True, nullable=False)
    ms_home_account_id = Column(String, nullable=True)
    ms_user_id = Column(String, nullable=True)
    access_token = Column(Text, nullable=True)
    refresh_token = Column(Text, nullable=True)
    expires_at = Column(Integer, nullable=True)  # Unix timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class MessageLog(Base):
    __tablename__ = "message_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    direction = Column(String, nullable=False)  # 'in' or 'out'
    payload_json = Column(Text, nullable=False)  # JSON string
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# Database setup
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables."""
    Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_user_by_phone(phone_number: str) -> Optional[User]:
    """Get user by phone number."""
    db = SessionLocal()
    try:
        return db.query(User).filter(User.phone_number == phone_number).first()
    finally:
        db.close()


def get_user_by_id(user_id: int) -> Optional[User]:
    """Get user by ID."""
    db = SessionLocal()
    try:
        return db.query(User).filter(User.id == user_id).first()
    finally:
        db.close()


def create_or_update_user(phone_number: str, ms_home_account_id: Optional[str] = None, 
                          ms_user_id: Optional[str] = None) -> User:
    """Create or update user."""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.phone_number == phone_number).first()
        if user:
            if ms_home_account_id:
                user.ms_home_account_id = ms_home_account_id
            if ms_user_id:
                user.ms_user_id = ms_user_id
        else:
            user = User(
                phone_number=phone_number,
                ms_home_account_id=ms_home_account_id,
                ms_user_id=ms_user_id
            )
            db.add(user)
        db.commit()
        db.refresh(user)
        return user
    finally:
        db.close()


def save_tokens_for_user(user_id: int, access_token: str, refresh_token: str, expires_at: int):
    """Save tokens for a user."""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.access_token = access_token
            user.refresh_token = refresh_token
            user.expires_at = expires_at
            db.commit()
    finally:
        db.close()


def get_tokens_for_user(user_id: int) -> Optional[User]:
    """Get user with tokens."""
    db = SessionLocal()
    try:
        return db.query(User).filter(User.id == user_id).first()
    finally:
        db.close()

