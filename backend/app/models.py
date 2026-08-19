import datetime
from typing import List, Optional
from sqlalchemy import ForeignKey, UniqueConstraint, String, Integer, Text, Float, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="editor", nullable=False) # "admin" or "editor"
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    
    publish_runs: Mapped[List["PublishRun"]] = relationship("PublishRun", back_populates="published_by")

class Show(Base):
    __tablename__ = "shows"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    synopsis: Mapped[str] = mapped_column(Text, nullable=False)
    section: Mapped[Optional[str]] = mapped_column(String(100), index=True, nullable=True) # e.g. "Trending Now"
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True) # e.g. "Kids"
    status: Mapped[str] = mapped_column(String(50), default="draft", index=True, nullable=False) # "draft" or "published"
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    
    seasons: Mapped[List["Season"]] = relationship(
        "Season", back_populates="show", cascade="all, delete-orphan"
    )

class Season(Base):
    __tablename__ = "seasons"
    __table_args__ = (
        UniqueConstraint("show_id", "season_number", name="uq_show_season_number"),
    )
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    show_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("shows.id", ondelete="CASCADE"), nullable=False
    )
    season_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    
    show: Mapped["Show"] = relationship("Show", back_populates="seasons")
    episodes: Mapped[List["Episode"]] = relationship(
        "Episode", back_populates="season", cascade="all, delete-orphan"
    )

class Episode(Base):
    __tablename__ = "episodes"
    __table_args__ = (
        UniqueConstraint("content_group", "language", name="uq_content_group_language"),
    )
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    season_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("seasons.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    episode_number: Mapped[int] = mapped_column(Integer, nullable=False)
    content_group: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    language: Mapped[str] = mapped_column(String(50), index=True, nullable=False) # e.g. "en", "hi"
    duration: Mapped[Optional[int]] = mapped_column(Integer, nullable=True) # duration in seconds
    status: Mapped[str] = mapped_column(String(50), default="draft", index=True, nullable=False) # "draft" or "published"
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    
    season: Mapped["Season"] = relationship("Season", back_populates="episodes")
    artworks: Mapped[List["Artwork"]] = relationship(
        "Artwork", back_populates="episode", cascade="all, delete-orphan"
    )

class Artwork(Base):
    __tablename__ = "artworks"
    __table_args__ = (
        UniqueConstraint("episode_id", "type", name="uq_episode_id_artwork_type"),
    )
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    episode_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("episodes.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False) # "poster", "banner", "thumbnail"
    filepath: Mapped[str] = mapped_column(String(500), nullable=False)
    width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    file_size_kb: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    
    episode: Mapped["Episode"] = relationship("Episode", back_populates="artworks")

class PublishRun(Base):
    __tablename__ = "publish_runs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    published_by_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    timestamp: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    status: Mapped[str] = mapped_column(String(50), nullable=False) # "success" or "failed"
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    published_by: Mapped[Optional["User"]] = relationship("User", back_populates="publish_runs")
