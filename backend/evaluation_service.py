
import threading
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from models import Conversation, Message
from tms_client import TMSClient
from sync_service import (
    get_or_create_shipment,
    record_ndr_event,
)


# Evaluator API keys remain in process memory only.
# They are never written to the database or printed.
_evaluation_clients: dict[int, TMSClient] = {}
_clients_lock = threading.Lock()


def get_evaluation_client(conversation_id: int) -> TMSClient:
    """Retrieve the TMS client associated with an evaluation conversation."""

    with _clients_lock:
        client = _evaluation_clients.get(conversation_id)

    if client is None:
        raise ValueError(
            "TMS client unavailable for this conversation. "
            "The evaluation service may have restarted."
        )

    return client


def normalize_language(language: str | None) -> str:
    """Normalize supported language names and codes."""

    if not language:
        return "en"

    value = language.strip().lower().replace("_", "-")

    if value in {"hi", "hindi"}:
        return "hi"

    if value in {"hinglish", "hi-en"}:
        return "hinglish"

    if value in {"ta", "tamil"}:
        return "ta"

    if value.startswith("ta-"):
        return "ta"

    if value.startswith("hi-"):
        return "hi"

    return "en"


def get_opening_message(language: str, brand: str | None = None) -> str:
    """Generate a short, language-aware opening message."""

    brand_text = f" regarding your {brand} order" if brand else ""

    messages = {
        "en": (
            f"Hi! We're contacting you{brand_text} because "
            "a delivery attempt could not be completed. "
            "Would you like us to try delivering again, "
            "or is there something we can help you resolve?"
        ),
        "hi": (
            "नमस्ते! आपके ऑर्डर की डिलीवरी पूरी नहीं हो पाई। "
            "क्या आप दोबारा डिलीवरी का प्रयास करवाना चाहेंगे, "
            "या हम किसी और तरीके से आपकी मदद कर सकते हैं?"
        ),
        "hinglish": (
            "Hi! Aapke order ki delivery complete nahi ho paayi. "
            "Kya aap chahenge ki hum delivery dobara try karein, "
            "ya hum kisi aur tarah aapki help kar sakte hain?"
        ),
        "ta": (
            "வணக்கம்! உங்கள் ஆர்டரை டெலிவரி செய்ய முடியவில்லை. "
            "மீண்டும் டெலிவரி முயற்சி செய்ய வேண்டுமா, "
            "அல்லது வேறு ஏதாவது உதவி தேவையா?"
        ),
    }

    return messages.get(language, messages["en"])


def create_evaluation_conversation(
    db: Session,
    awb: str,
    api_key: str,
) -> dict:
    """
    Create an evaluation conversation for an AWB.

    Fetches the NDR and shipment from the TMS, synchronizes
    local shipment data, and creates an opening conversation.
    """

    if not isinstance(awb, str) or not awb.strip():
        raise ValueError("A valid AWB must be supplied.")

    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError("A valid TMS API key must be supplied.")

    awb = awb.strip()
    client = TMSClient(api_key=api_key.strip())

    # Fetch the NDR associated with this AWB.
    ndr_response = client.get_ndr_by_awb(awb)
    ndr_records = ndr_response.get("data", [])

    ndr = next(
        (
            record
            for record in ndr_records
            if record.get("awb") == awb
        ),
        None,
    )

    if ndr is None:
        raise ValueError(f"No NDR found for AWB {awb}.")

    if ndr.get("status") != "open":
        raise ValueError("This NDR is not open for resolution.")

    # Fetch current shipment information.
    shipment_data = client.get_shipment(awb)

    if shipment_data.get("awb") != awb:
        raise ValueError("TMS returned a mismatched shipment.")

    customer = ndr.get("customer") or {}
    brand = ndr.get("brand")

    language = normalize_language(
        customer.get("preferred_language")
    )

    # Never initiate proactive contact if the customer opted out.
    opted_out = shipment_data.get("opted_out") is True

    try:
        # Reuse the existing synchronization logic.
        shipment, _ = get_or_create_shipment(db, ndr)
        record_ndr_event(db, shipment, ndr)

        shipment.status = shipment_data.get(
            "status",
            shipment.status,
        )
        shipment.opted_out = opted_out

        initial_state = {
            "version": 1,
            "intent": None,
            "language": language,
            "status": "resolved" if opted_out else "open",
            "collected_data": {},
            "missing_fields": [],
            "last_question": None,
            "attempt_count": 0,
            "next_step": "no_contact" if opted_out else "await_customer",
            "requires_human": False,
            "ready_for_action": False,
        }

        conversation = Conversation(
            shipment_id=shipment.id,
            status="resolved" if opted_out else "open",
            language=language,
            channel="evaluation",
            state_data=initial_state,
            outcome="opt_out" if opted_out else None,
            resolution_notes=(
                "Existing TMS opt-out respected."
                if opted_out
                else None
            ),
            resolved_at=datetime.now(timezone.utc) if opted_out else None,
        )

        db.add(conversation)
        db.flush()

        messages = []

        if not opted_out:
            greeting = get_opening_message(language, brand)

            opening_message = Message(
                conversation_id=conversation.id,
                sender="assistant",
                content=greeting,
                delivery_status="sent",
                idempotency_key=f"eval-opening-{conversation.id}",
                message_metadata={"type": "opening_greeting"},
            )

            db.add(opening_message)
            messages.append({"text": greeting})

        db.commit()

    except Exception:
        db.rollback()
        raise

    # Keep the client only after the database transaction succeeds.
    with _clients_lock:
        _evaluation_clients[conversation.id] = client

    return {
        "conversation_id": conversation.id,
        "messages": messages,
    }
