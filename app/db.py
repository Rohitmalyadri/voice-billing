from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import DateTime, Integer, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.config import settings


class Base(DeclarativeBase):
    pass


class ShopSettings(Base):
    __tablename__ = "shop_settings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shop_name: Mapped[str] = mapped_column(String(200), default="My Shop")
    address: Mapped[str] = mapped_column(String(500), default="")
    phone: Mapped[str] = mapped_column(String(50), default="")
    footer_text: Mapped[str] = mapped_column(String(200), default="Thank you, visit again")
    paper_size: Mapped[str] = mapped_column(String(10), default="a4")


class Bill(Base):
    __tablename__ = "bills"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bill_no: Mapped[int] = mapped_column(Integer, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    total_paise: Mapped[int] = mapped_column(Integer)


if settings.database_url.startswith("sqlite:///"):
    Path(settings.database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(settings.database_url, future=True)


def initialize_database() -> None:
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        if session.get(ShopSettings, 1) is None:
            session.add(ShopSettings(id=1))
            session.commit()


def get_settings(session: Session) -> ShopSettings:
    return session.get(ShopSettings, 1) or ShopSettings(id=1)


def next_bill_number(session: Session) -> int:
    current = session.scalars(select(Bill.bill_no).order_by(Bill.bill_no.desc())).first()
    return (current or 0) + 1
