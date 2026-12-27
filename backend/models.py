
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Numeric,
    Boolean,
    UniqueConstraint,
    func,
)

from sqlalchemy.dialects.postgresql import JSONB

from database import Base


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(150), nullable=False, unique=True, index=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)

    # TMS identification
    awb = Column(String(100), nullable=False, unique=True, index=True)
    tms_shipment_id = Column(String(100), nullable=True, index=True)

    # Company relationship
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)

    # Delivery information
    status = Column(String(50), nullable=False, default="NDR")
    failure_reason = Column(String(100), nullable=True)
    courier_remark = Column(String(500), nullable=True)
    attempt_number = Column(Integer, nullable=False, default=1)
    latest_ndr_at = Column(DateTime(timezone=True), nullable=True)

    # Payment information
    payment_mode = Column(String(30), nullable=True)
    cod_amount = Column(Numeric(10, 2), nullable=True)

    # Customer information
    customer_name = Column(String(150), nullable=True)
    preferred_language = Column(String(30), nullable=True)

    # Privacy and control
    opted_out = Column(Boolean, nullable=False, default=False)

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class Conversation(Base):
    __tablename__ = "conversations"

    __table_args__ = (
        UniqueConstraint(
            "channel",
            "external_id",
            name="uq_conversations_channel_external_id",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    # Shipment being discussed
    shipment_id = Column(
        Integer,
        ForeignKey("shipments.id"),
        nullable=False,
        index=True,
    )

    # Conversation state
    status = Column(String(30), nullable=False, default="open")
    language = Column(String(30), nullable=True)
    channel = Column(
        String(30),
        nullable=False,
        default="evaluation",
        server_default="evaluation",
    )
    external_id = Column(String(150), nullable=True)

    # Structured conversation state
    state_data = Column(JSONB, nullable=False, default=dict, server_default="{}")

    # Resolution
    outcome = Column(String(100), nullable=True)
    resolution_notes = Column(String(500), nullable=True)

    # Human intervention
    human_takeover = Column(Boolean, nullable=False, default=False)

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    resolved_at = Column(DateTime(timezone=True), nullable=True)


class Message(Base):
    __tablename__ = "messages"

    __table_args__ = (
        UniqueConstraint(
            "conversation_id",
            "idempotency_key",
            name="uq_messages_conversation_idempotency",
        ),
        UniqueConstraint(
            "conversation_id",
            "provider_message_id",
            name="uq_messages_conversation_provider_id",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    # Conversation this message belongs to
    conversation_id = Column(
        Integer,
        ForeignKey("conversations.id"),
        nullable=False,
        index=True,
    )

    # Who sent the message?
    sender = Column(String(30), nullable=False)

    # Message content
    content = Column(String(2000), nullable=False)

    # Message delivery state
    delivery_status = Column(String(30), nullable=True)

    # Duplicate prevention and provider integration
    idempotency_key = Column(String(150), nullable=True)
    provider_message_id = Column(String(150), nullable=True)

    # Additional structured information
    message_metadata = Column(JSONB, nullable=True)

    # Timestamp
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class ShipmentEvent(Base):
    __tablename__ = "shipment_events"

    id = Column(Integer, primary_key=True, index=True)

    tms_ndr_id = Column(
        String(100),
        nullable=True,
        unique=True,
        index=True,
    )

    # Shipment associated with this event
    shipment_id = Column(
        Integer,
        ForeignKey("shipments.id"),
        nullable=False,
        index=True,
    )

    # Event details
    event_type = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)

    # Additional structured information
    event_data = Column(JSONB, nullable=True)

    # Event origin
    source = Column(String(50), nullable=False, default="dellivery")

    # Timestamp
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
