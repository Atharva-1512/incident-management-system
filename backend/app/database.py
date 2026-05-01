from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
import os
import json

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./ims.db")

engine = create_async_engine(DATABASE_URL, echo=True)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class WorkItemDB(Base):
    __tablename__ = "work_items"

    id = Column(Integer, primary_key=True, index=True)
    component_id = Column(String, index=True)
    state = Column(String)
    start_time = Column(DateTime)
    end_time = Column(DateTime, nullable=True)
    mttr = Column(Float, nullable=True)
    rca_root_cause = Column(Text, nullable=True)
    rca_fix = Column(Text, nullable=True)
    rca_prevention = Column(Text, nullable=True)
    signal_ids = Column(Text)  # JSON list of signal ids
    severity = Column(String)

class SignalDB(Base):
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, index=True)
    component_id = Column(String, index=True)
    timestamp = Column(DateTime)
    error_message = Column(Text)
    severity = Column(String)
    work_item_id = Column(Integer, ForeignKey("work_items.id"), nullable=True)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)