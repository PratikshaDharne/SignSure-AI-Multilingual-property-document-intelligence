from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .database import Base


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(190), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    preferred_language = Column(String(5), default="en")
    created_at = Column(DateTime, default=_now)
    analyses = relationship("Analysis", back_populates="user", cascade="all,delete")


class Analysis(Base):
    __tablename__ = "analyses"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    title = Column(String(200), default="Property analysis")
    language = Column(String(5), default="en")
    status = Column(String(20), default="completed")
    overall_risk = Column(String(20), default="low")
    result = Column(JSON)  # full report JSON
    created_at = Column(DateTime, default=_now)
    user = relationship("User", back_populates="analyses")
    documents = relationship("Document", back_populates="analysis", cascade="all,delete")


class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"), index=True, nullable=False)
    filename = Column(String(255))
    stored_path = Column(String(500))
    doc_type = Column(String(60))
    doc_type_confidence = Column(String(10))
    text = Column(Text(length=16_000_000))
    ocr_used = Column(Integer, default=0)
    entities = Column(JSON)
    created_at = Column(DateTime, default=_now)
    analysis = relationship("Analysis", back_populates="documents")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, index=True, nullable=True)
    action = Column(String(80))
    detail = Column(Text)
    created_at = Column(DateTime, default=_now)
