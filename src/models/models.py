from sqlalchemy import create_engine, Column, Integer, String, DateTime, BigInteger, ForeignKey, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import os
from dotenv import load_dotenv
from datetime import datetime
import time

load_dotenv()

# Database connection with retry
def create_engine_with_retry(url, max_retries=10, delay=5):
    for attempt in range(max_retries):
        try:
            engine = create_engine(url)
            # Test connection
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return engine
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"Database connection failed (attempt {attempt + 1}/{max_retries}): {e}")
                time.sleep(delay)
            else:
                raise e

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/seotda_bot")
engine = create_engine_with_retry(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(BigInteger, unique=True, index=True)
    username = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    total_games = Column(Integer, default=0)
    total_wins = Column(Integer, default=0)
    warnings = Column(Integer, default=0)  # 경고 수 추가

class Game(Base):
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    players = Column(String)  # JSON string of player ids
    winner_id = Column(Integer, ForeignKey("users.id"))
    scores = Column(String)  # JSON string of scores

class Score(Base):
    __tablename__ = "scores"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    game_id = Column(Integer, ForeignKey("games.id"))
    score = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

class Warning(Base):
    __tablename__ = "warnings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    warned_by = Column(Integer, ForeignKey("users.id"))  # 경고한 관리자
    reason = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class AdminLog(Base):
    __tablename__ = "admin_logs"

    id = Column(Integer, primary_key=True, index=True)
    action = Column(String)  # ban, mute, warn 등
    target_user_id = Column(BigInteger)
    admin_user_id = Column(BigInteger)
    reason = Column(String, nullable=True)
    chat_id = Column(BigInteger)  # 그룹 ID
    created_at = Column(DateTime, default=datetime.utcnow)

# Create tables
Base.metadata.create_all(bind=engine)