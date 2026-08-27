from datetime import datetime

from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Float
from sqlalchemy import DateTime

from app.database import Base


class RecoveryCase(Base):

    __tablename__ = "recovery_cases"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    case_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False,
    )

    payment_id = Column(
        String,
        index=True,
        nullable=True,
    )

    order_id = Column(
        String,
        index=True,
        nullable=True,
    )

    amount = Column(
        Integer,
        nullable=False,
    )

    currency = Column(
        String,
        default="INR",
    )

    payment_method = Column(
        String,
        nullable=True,
    )

    failure_code = Column(
        String,
        nullable=True,
    )

    failure_reason = Column(
        String,
        nullable=True,
    )

    failure_description = Column(
        String,
        nullable=True,
    )

    # AI fields
    failure_type = Column(
        String,
        nullable=True,
    )

    diagnosis = Column(
        String,
        nullable=True,
    )

    recovery_probability = Column(
        Float,
        nullable=True,
    )

    priority = Column(
        String,
        default="medium",
    )

    recommended_action = Column(
        String,
        nullable=True,
    )

    retry_after_minutes = Column(
        Integer,
        nullable=True,
    )

    recovery_strategy = Column(
        String,
        nullable=True,
    )

    customer_message = Column(
        String,
        nullable=True,
    )

    status = Column(
        String,
        default="open",
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
    )

    recovered_at = Column(
        DateTime,
        nullable=True,
    )