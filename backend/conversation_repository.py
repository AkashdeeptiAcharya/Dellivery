
from copy import deepcopy

from sqlalchemy.orm import Session

from models import Conversation


def get_conversation(db: Session, conversation_id: int):
    """Retrieve a conversation by its database ID."""

    return (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id)
        .first()
    )


def get_conversation_state(db: Session, conversation_id: int):
    """Load a conversation's structured state."""

    conversation = get_conversation(db, conversation_id)

    if conversation is None:
        raise ValueError(
            f"Conversation {conversation_id} does not exist."
        )

    return deepcopy(conversation.state_data or {})


def save_conversation_state(
    db: Session,
    conversation_id: int,
    state: dict,
):
    """Update a conversation's structured state."""

    if not isinstance(state, dict):
        raise ValueError("Conversation state must be a dictionary.")

    conversation = get_conversation(db, conversation_id)

    if conversation is None:
        raise ValueError(
            f"Conversation {conversation_id} does not exist."
        )

    conversation.state_data = deepcopy(state)

    db.flush()

    return conversation


def update_conversation_status(
    db: Session,
    conversation_id: int,
    status: str,
):
    """Update the lifecycle status of a conversation."""

    allowed_statuses = {
        "open",
        "awaiting_customer",
        "resolved",
        "escalated",
    }

    if status not in allowed_statuses:
        raise ValueError(f"Invalid conversation status: {status}")

    conversation = get_conversation(db, conversation_id)

    if conversation is None:
        raise ValueError(
            f"Conversation {conversation_id} does not exist."
        )

    conversation.status = status

    db.flush()

    return conversation
