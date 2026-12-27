
from copy import deepcopy


STATE_VERSION = 1

# Information required before each action can be executed.
REQUIRED_FIELDS = {
    "address_update": ["line1", "landmark", "pincode"],
    "reattempt": ["date", "slot"],
    "prepaid": ["payment_confirmed"],
    "rto": [],
}

# Fields the state manager is allowed to collect.
ALLOWED_FIELDS = {
    "line1",
    "landmark",
    "pincode",
    "date",
    "slot",
    "payment_confirmed",
}


def create_initial_state(action, language="en"):
    """Create the initial working state for a conversation."""

    if action not in REQUIRED_FIELDS:
        raise ValueError(f"Unsupported action: {action}")

    state = {
        "version": STATE_VERSION,
        "intent": action,
        "language": language,
        "status": "open",
        "collected_data": {},
        "missing_fields": [],
        "last_question": None,
        "attempt_count": 0,
        "next_step": None,
        "requires_human": False,
        "ready_for_action": False,
    }

    return refresh_state(state)


def refresh_state(state):
    """Recalculate missing information and action readiness."""

    updated = deepcopy(state)

    action = updated["intent"]
    collected = updated["collected_data"]

    required = REQUIRED_FIELDS.get(action, [])

    missing = []

    for field in required:
        value = collected.get(field)

        if field == "payment_confirmed":
            if value is not True:
                missing.append(field)
        elif value is None or value == "":
            missing.append(field)

    updated["missing_fields"] = missing
    updated["ready_for_action"] = len(missing) == 0

    if updated["requires_human"]:
        updated["next_step"] = "human_review"
    elif missing:
        updated["next_step"] = f"collect_{missing[0]}"
    elif action in {"address_update", "reattempt", "prepaid", "rto"}:
        updated["next_step"] = "validate_and_execute"
    else:
        updated["next_step"] = "respond_to_customer"

    return updated


def update_collected_data(state, extracted_data):
    """
    Merge newly extracted information into the state.

    extracted_data must come from a trusted extraction layer.
    This function does not interpret raw customer messages.
    """

    updated = deepcopy(state)

    if not isinstance(extracted_data, dict):
        raise ValueError("extracted_data must be a dictionary")

    for field, value in extracted_data.items():
        if field not in ALLOWED_FIELDS:
            continue

        if value is None:
            continue

        if field == "payment_confirmed":
            if isinstance(value, bool):
                updated["collected_data"][field] = value
            continue

        if isinstance(value, str):
            value = value.strip()

            if value:
                updated["collected_data"][field] = value

    return refresh_state(updated)


def record_question(state, question):
    """Record a question asked by the agent."""

    updated = deepcopy(state)

    updated["last_question"] = question
    updated["attempt_count"] += 1

    return updated


def request_human_review(state):
    """Mark a conversation for human intervention."""

    updated = deepcopy(state)

    updated["requires_human"] = True
    updated["status"] = "escalated"

    return refresh_state(updated)
