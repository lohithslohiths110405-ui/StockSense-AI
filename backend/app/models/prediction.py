"""Prediction database model."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Prediction(Base):
    """Stored model forecast and its later observed outcome."""

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ticker: Mapped[str] = mapped_column(String(15), nullable=False)
    market: Mapped[str] = mapped_column(String(10), nullable=False)
    actual_closing_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    predicted_closing_price: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    predicted_return: Mapped[Decimal] = mapped_column(Numeric(12, 8), nullable=False)
    prediction_date: Mapped[date] = mapped_column(Date, nullable=False)
    target_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="predictions")

    @property
    def status(self) -> Literal["Pending", "Completed"]:
        """Return the persisted outcome state without duplicating it in PostgreSQL."""

        return "Completed" if self.actual_closing_price is not None else "Pending"

    @property
    def difference_amount(self) -> Decimal | None:
        """Return the absolute predicted-versus-actual price difference."""

        if self.status != "Completed" or self.actual_closing_price is None:
            return None
        return abs(
            Decimal(str(self.predicted_closing_price))
            - Decimal(str(self.actual_closing_price))
        ).quantize(Decimal("0.000001"))

    @property
    def difference_percentage(self) -> Decimal | None:
        """Return difference amount as a percentage of the actual close."""

        actual = (
            Decimal(str(self.actual_closing_price))
            if self.actual_closing_price is not None
            else None
        )
        if self.status != "Completed" or actual is None or actual == 0:
            return None
        difference = self.difference_amount
        if difference is None:
            return None
        return (difference / actual * Decimal("100")).quantize(Decimal("0.000001"))


from app.models.user import User
