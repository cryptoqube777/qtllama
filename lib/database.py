"""Database module for Ollama Request Manager using SQLAlchemy + SQLite FTS5."""

import json
from typing import Optional, List
from sqlalchemy import (
    create_engine, Column, Integer, String, Text, Boolean, Float,
    Index, event, text
)
from sqlalchemy.orm import declarative_base, Session
from sqlalchemy.exc import IntegrityError

Base = declarative_base()


class Request(Base):
    __tablename__ = "requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(Text, nullable=False, unique=True)
    model = Column(Text, nullable=False)
    system_prompt = Column(Text, nullable=True, default=None)
    user_prompt = Column(Text, nullable=False)
    think = Column(Boolean, nullable=False, default=True)
    num_ctx = Column(Integer, nullable=True, default=None)
    num_thread = Column(Integer, nullable=True, default=None)
    num_keep = Column(Integer, nullable=True, default=None)
    num_predict = Column(Integer, nullable=True, default=None)
    top_k = Column(Integer, nullable=True, default=None)
    top_p = Column(Float, nullable=True, default=None)
    repeat_last_n = Column(Integer, nullable=True, default=None)
    temperature = Column(Float, nullable=True, default=None)
    repeat_penalty = Column(Float, nullable=True, default=None)
    presence_penalty = Column(Float, nullable=True, default=None)
    frequency_penalty = Column(Float, nullable=True, default=None)
    output_format = Column(Text, nullable=False, default="text")
    output_schemas = Column(Text, nullable=True, default=None)
    tools = Column(Text, nullable=True, default=None)

    __table_args__ = (
        Index("ix_requests_title", "title"),
        Index("ix_requests_system_prompt", "system_prompt"),
        Index("ix_requests_user_prompt", "user_prompt"),
    )

    def to_dict(self) -> dict:
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}

    @classmethod
    def from_dict(cls, data: dict) -> "Request":
        valid_keys = {c.name for c in cls.__table__.columns} - {"id"}
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)


class Database:
    def __init__(self, db_path: str = "requests.db"):
        self.engine = create_engine(f"sqlite:///{db_path}", echo=False)
        self._setup()

    def _setup(self):
        Base.metadata.create_all(self.engine)
        self._create_fts_table()

    def _create_fts_table(self):
        with self.engine.connect() as conn:
            conn.execute(text("""
                CREATE VIRTUAL TABLE IF NOT EXISTS requests_fts
                USING fts5(
                    title,
                    model,
                    system_prompt,
                    user_prompt,
                    content=requests,
                    content_rowid=id
                )
            """))
            # Triggers to keep FTS in sync
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS requests_ai AFTER INSERT ON requests BEGIN
                    INSERT INTO requests_fts(rowid, title, model, system_prompt, user_prompt)
                    VALUES (new.id, new.title, new.model, new.system_prompt, new.user_prompt);
                END
            """))
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS requests_ad AFTER DELETE ON requests BEGIN
                    INSERT INTO requests_fts(requests_fts, rowid, title, model, system_prompt, user_prompt)
                    VALUES ('delete', old.id, old.title, old.model, old.system_prompt, old.user_prompt);
                END
            """))
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS requests_au AFTER UPDATE ON requests BEGIN
                    INSERT INTO requests_fts(requests_fts, rowid, title, model, system_prompt, user_prompt)
                    VALUES ('delete', old.id, old.title, old.model, old.system_prompt, old.user_prompt);
                    INSERT INTO requests_fts(rowid, title, model, system_prompt, user_prompt)
                    VALUES (new.id, new.title, new.model, new.system_prompt, new.user_prompt);
                END
            """))
            conn.commit()

    def get_session(self) -> Session:
        return Session(self.engine)

    def save_request(self, data: dict) -> tuple[bool, str]:
        """Save or update a request. Returns (success, message)."""
        with self.get_session() as session:
            try:
                existing = session.query(Request).filter_by(title=data.get("title")).first()
                if existing:
                    for k, v in data.items():
                        if hasattr(existing, k) and k != "id":
                            setattr(existing, k, v)
                    session.commit()
                    return True, "Request updated successfully."
                else:
                    req = Request.from_dict(data)
                    session.add(req)
                    session.commit()
                    return True, "Request saved successfully."
            except IntegrityError as e:
                session.rollback()
                return False, f"Database error: {e}"
            except Exception as e:
                session.rollback()
                return False, f"Error: {e}"

    def get_all_titles(self) -> List[dict]:
        """Get all request titles for the sidebar list."""
        with self.get_session() as session:
            rows = session.query(Request.id, Request.title, Request.model).all()
            return [{"id": r.id, "title": r.title, "model": r.model} for r in rows]

    def search_fts(self, query: str) -> List[dict]:
        """Full-text search across title, model, system_prompt, user_prompt."""
        if not query.strip():
            return self.get_all_titles()
        with self.engine.connect() as conn:
            result = conn.execute(text("""
                SELECT r.id, r.title, r.model
                FROM requests r
                JOIN requests_fts fts ON r.id = fts.rowid
                WHERE requests_fts MATCH :query
                ORDER BY rank
            """), {"query": query + "*"})
            rows = result.fetchall()
            return [{"id": r[0], "title": r[1], "model": r[2]} for r in rows]

    def get_request_by_id(self, request_id: int) -> Optional[dict]:
        """Load a full request by ID."""
        with self.get_session() as session:
            req = session.query(Request).filter_by(id=request_id).first()
            if req:
                return req.to_dict()
            return None

    def delete_request(self, request_id: int) -> tuple[bool, str]:
        with self.get_session() as session:
            try:
                req = session.query(Request).filter_by(id=request_id).first()
                if req:
                    session.delete(req)
                    session.commit()
                    return True, "Deleted."
                return False, "Not found."
            except Exception as e:
                session.rollback()
                return False, str(e)
