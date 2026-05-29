from __future__ import annotations
import enum
import uuid
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, String, Text, func

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base

class UserRole(strm, enum.Enum):
    citizen= "citizen"
    admin= "admin"
    authority= "authoritty"

class IssueCategory(str,enum.Enum):
    pothole = "pothole"
    garbage = "garbage"
    flood = "flood"
    broken_light = "broken_light"
    broken_road = "broken_road"
    water_leak = "water_leak"
    fallen_tree = "fallen_tree"
    fire= "fire"
    other = "other"

class IssueStatus(str, enum.Enum):
    pending = "pending"
    in_progress = "in_progress"
    resolved = "resolved"
    rejected = "rejected"

class AddressType(str, enum.Enum):
    parmanent= "permanent"
    temporary= "temporary"
    office = "office"
    shelter = "shelter"

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    full_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role_enum"),
        nullable=False,
        default=UserRole.citizen,
    )

    trust_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=50.0,
        server_default="50.0",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    reported_issues: Mapped[list["Issue"]] = relationship(
        back_populates="reporter",
        cascade="all, delete-orphan",
    )

    last_seen_at: Mapped[datetime]= mapped_column(
        DateTime(timezone= True),
        nullable= False,
        server_default= func.now(),
        onupdate= func.now(),
    )

    current_locationm: Mapped["UserLocation | None"] = relationship(
        "UserLocation",
        back_populates="user",
        uselist= False,
        cascade= "all, delete-orphan",
    )

    address: Mapped[list["UserAddress"]] = relationship(
        "UserAddress",
        back_populates= "user"
        cascade="all, delete-orphan"
    )

class UserLocation(Base):
    __tablename__= "user_location"
    id: Mapped[uuid.UUID]= mapped_column(
        UUID(as_uuid= True),
        primary_key= True,
        default= uuid.uuid4,
    )
    
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    latitude: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    longitude: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    accuracy_meters: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped["User"] = relationship(
        "User",
        back_populates="current_location",
    )

class UserAddress(Base):
    __tablename__ = "user_addresses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    address_type: Mapped[AddressType] = mapped_column(
        Enum(AddressType, name="address_type_enum"),
        nullable=False,
    )

    address_line: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    state: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    country: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    postal_code: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    latitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    longitude: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["User"] = relationship(
        "User",
        back_populates="addresses",
    )

class Issue(Base):
    __tablename__= "issues"

    id: Mapped[uuid.UUID]= mapped_column(
        UUID(as_uuid= True),
        primary_key= True,
        default= uuid.uuid4,
        index= True,
    )

    title: Mapped[str]= mapped_column(
        String(255),
        nullable= False,
    )

    description: Mapped[str]= mapped_column(
        Text,
        nullable= False,
    )

    category: Mapped[IssueCategory]= mapped_column(
        enum(IssueCategory, name="issue_category_enum"),
        nullable= False,
    )

    status: Mapped[IssueStatus]= mapped_column(
        enum(IssueStatus, name= "issue_status_enum"),
        nullable= False,
    )

    severity_score: Mapped[float]= mapped_column(
        float,
        nullable= False,
        default= 0.0,
        server_default= "0.0"
    )

    latitude: Mapped[float]= mapped_column(
        float,
        nullable= False,
    )

    longitude: Mapped[float]= mapped_column(
        float,
        nullable= False,
    )

    image_path: Mapped[str]= mapped_column(
        String,
        nullable= False,
    )

    reporter_id: Mapped[uuid.UUID]= mapped_column(
        uuid(as_uuid= True),
        ForeignKey("user_id",ondelete="CASCADE"),
        nullable= False,
        index= True,
    )
    
    is_duplicate: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("issues.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    reporter: Mapped["User"] = relationship(
        "User",
        back_populates="reported_issues",
        foreign_keys=[reporter_id],
    )

    original_issue: Mapped["Issue | None"] = relationship(
        "Issue",
        remote_side=[id],
        foreign_keys=[duplicate_of_id],
        backref="duplicates",
    )
