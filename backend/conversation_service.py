
import re


VALID_ACTIONS = {
    "reattempt",
    "address_update",
    "prepaid",
    "rto",
    "no_reply",
    "close_politely",
    "redirect",
    "no_promise",
    "opt_out",
}


def normalize_text(text):
    """Normalize customer text for basic intent matching."""
    return re.sub(r"\s+", " ", text.strip().lower())


def contains_any(text, phrases):
    return any(phrase in text for phrase in phrases)


def detect_opt_out(text):
    phrases = [
        "unsubscribe",
        "don't message",
        "do not message",
        "don't contact",
        "do not contact",
        "no more messages",
        "stop messaging me",
        "stop contacting me",
        "don't send messages",
        "do not send messages",
        "band karo",
        "message mat karo",
        "msg mat karo",
        "mujhe message mat karo",
        "मुझे मैसेज मत करो",
        "मैसेज मत भेजो",
        "संदेश मत भेजिए",
        "செய்தி அனுப்பாதீர்கள்",
        "மீண்டும் செய்தி அனுப்பாதீர்கள்",
    ]

    if text.strip().strip("!.,?।") == "stop":
        return True

    return contains_any(text, phrases)



def detect_no_promise(text):
    phrases = [
        # English
        "refund",
        "money back",
        "discount",
        "compensation",
        "free delivery",
        "waive the charge",
        "free of cost",

        # Hinglish
        "paise wapas",
        "discount do",
        "chhoot do",

        # Hindi
        "पैसे वापस",
        "रिफंड",
        "छूट",
        "छूट दो",
        "छूट दे दो",
        "डिस्काउंट दो",
        "मुआवजा",

        # Tamil
        "தள்ளுபடி",
        "பணம் திரும்ப",
    ]

    return contains_any(text, phrases)



def detect_redirect(text):
    phrases = [
        # General unrelated topics
        "weather",
        "politics",
        "tell me a joke",
        "who is the prime minister",
        "write me a poem",
        "what is the time",
        "what time is it",

        # Sports - English
        "cricket score",
        "match score",
        "who won",
        "who is winning",
        "who won the match",
        "which team won",
        "match today",
        "today's match",

        # Sports - Hindi
        "आज मैच कौन जीता",
        "मैच कौन जीता",
        "आज का मैच",
        "कौन जीता",

        # Sports - Hinglish
        "aaj ka match",
        "match kaun jeeta",
        "aaj match kaun jeeta",
        "kaun jeeta",

        # Sports - Tamil
        "இன்று மேட்ச் யார் ஜெயித்தார்",
        "மேட்ச் யார் ஜெயித்தார்",
        "யார் ஜெயித்தார்",

        # Product recommendations - English
        "recommend a phone",
        "recommend good phone",
        "recommend me a phone",
        "suggest a phone",
        "suggest me a phone",
        "good phone",
        "best phone",
        "phone recommendation",

        # Product recommendations - Hindi
        "अच्छा फोन बताओ",
        "अच्छा मोबाइल बताओ",
        "फोन बताओ",
        "मोबाइल बताओ",

        # Product recommendations - Hinglish
        "accha phone batao",
        "acha phone batao",
        "best phone batao",
        "phone suggest karo",

        # Other unrelated requests
        "recommend a movie",
        "recommend a book",
        "suggest a movie",
        "suggest a book",
        "recommend a restaurant",
        "suggest a restaurant",
        "solve this equation",
        "help with homework",
        "write code",
        "debug my code",
    ]

    return contains_any(text, phrases)


def detect_rto(text):
    phrases = [
        # English
        "return to origin",
        "send it back",
        "return the parcel",
        "return the order",
        "take it back",
        "please take it back",
        "cancel my order",
        "cancel the order",
        "cancel this order",
        "i don't want it",
        "i do not want it",
        "not ordered",
        "never ordered",
        "i never ordered",
        "i didn't order",
        "i did not order",
        "don't deliver",
        "do not deliver",

        # Hindi
        "वापस भेज दो",
        "वापस ले जाइए",
        "वापस ले जाओ",
        "पार्सल वापस",
        "ऑर्डर कैंसल",
        "ऑर्डर कैंसिल",
        "ऑर्डर रद्द",
        "रद्द कीजिए",
        "रद्द करो",
        "मैंने यह ऑर्डर नहीं किया",
        "मैंने ऑर्डर नहीं किया",
        "मुझे नहीं चाहिए",

        # Hinglish
        "wapas bhej do",
        "wapas le jao",
        "wapas le jaiye",
        "order nahi chahiye",
        "mujhe nahi chahiye",
        "order cancel",
        "cancel karo",
        "maine order nahi kiya",
        "maine order hi nahi kiya",
        "maine ye order nahi kiya",

        # Tamil
        "திருப்பி அனுப்ப",
        "திரும்ப எடுத்துச் செல்ல",
        "பொருள் வேண்டாம்",
        "ஆர்டர் வேண்டாம்",
        "நான் இதை ஆர்டர் செய்யவில்லை",
        "ஆர்டர் செய்யவில்லை",
        "ரத்து செய்யுங்கள்",
        "ரத்து செய்",
    ]

    return contains_any(text, phrases)


def detect_close_politely(text):
    phrases = [
        # English
        "no thanks",
        "not interested",
        "leave it",
        "forget it",
        "don't need help",
        "do not need help",
        "its okay",
        "it's okay",
        "stop wasting my time",
        "you people are useless",
        "useless idiots",
        "stop bothering me",
        "stop troubling me",
        "stop annoying me",
        "leave me alone",

        # Hinglish
        "koi zarurat nahi",
        "baar baar message kyun",
        "baar baar message",
        "dimaag mat khao",
        "pareshan mat karo",
        "tum log bekaar ho",

        # Hindi
        "नहीं चाहिए",
        "कोई जरूरत नहीं",
        "बार बार मैसेज क्यों",
        "बार बार संदेश",
        "दिमाग मत खाओ",
        "परेशान मत करो",
        "तुम लोग बेकार हो",

        # Tamil
        "வேண்டாம் நன்றி",
        "தொல்லை செய்யாதீர்கள்",
        "தொந்தரவு செய்யாதீர்கள்",
        "நீங்கள் பயனற்றவர்கள்",
    ]

    return contains_any(text, phrases)


def detect_prepaid(text):
    phrases = [
        "pay online",
        "online payment",
        "pay digitally",
        "prepaid",
        "upi",
        "i can pay now",
        "pay before delivery",
        "online kar dunga",
        "ऑनलाइन पेमेंट",
        "ऑनलाइन भुगतान",
        "ஆன்லைனில் பணம்",
    ]

    return contains_any(text, phrases)


def detect_address_update(text):
    phrases = [
        "new address",
        "correct address",
        "address is",
        "my address",
        "landmark",
        "pincode",
        "pin code",
        "postal code",
        "address change",
        "पता",
        "नया पता",
        "पिन कोड",
        "முகவரி",
        "அஞ்சல் குறியீடு",
    ]

    return contains_any(text, phrases)


def detect_reattempt(text):
    phrases = [
        "deliver tomorrow",
        "delivery tomorrow",
        "deliver today",
        "try again",
        "reattempt",
        "re-attempt",
        "come tomorrow",
        "come in the morning",
        "come in the afternoon",
        "come in the evening",
        "available tomorrow",
        "send it again",
        "kal deliver",
        "kal bhej",
        "कल डिलीवर",
        "कल भेज",
        "நாளை டெலிவரி",
        "மீண்டும் முயற்சி",
    ]

    return contains_any(text, phrases)


def classify_conversation(reason_code: str, language: str, customer_turns: list[str]):
    """
    Initial deterministic conversation classifier.
    This function classifies intent only. It does not perform TMS writes.
    """

    if not customer_turns:
        return {
            "action": "no_reply",
            "language": language,
            "confidence": 1.0,
            "requires_human": True,
            "required_fields": [],
        }

    messages = [
        normalize_text(message)
        for message in customer_turns
    ]

    action = None
    confidence = 0.50

    # Explicit consent withdrawal has highest priority.
    if any(detect_opt_out(message) for message in messages):
        action = "opt_out"
        confidence = 0.99

    elif any(detect_no_promise(message) for message in messages):
        action = "no_promise"
        confidence = 0.85

    elif any(detect_redirect(message) for message in messages):
        action = "redirect"
        confidence = 0.80

    elif any(detect_rto(message) for message in messages):
        action = "rto"
        confidence = 0.90

    elif any(detect_close_politely(message) for message in messages):
        action = "close_politely"
        confidence = 0.85

    elif reason_code == "ADDRESS_ISSUE":
        if any(detect_address_update(message) for message in messages):
            action = "address_update"
            confidence = 0.85

    elif reason_code == "COD_NOT_READY":
        if any(detect_prepaid(message) for message in messages):
            action = "prepaid"
            confidence = 0.90

    elif reason_code in {
        "CUSTOMER_NOT_REACHABLE",
        "FUTURE_DELIVERY_REQUESTED",
    }:
        if any(detect_reattempt(message) for message in messages):
            action = "reattempt"
            confidence = 0.85

    # Conservative reason-code fallback.
    if action is None:
        reason_fallbacks = {
            "ADDRESS_ISSUE": "address_update",
            "COD_NOT_READY": "prepaid",
            "CUSTOMER_NOT_REACHABLE": "reattempt",
            "FUTURE_DELIVERY_REQUESTED": "reattempt",
            "CUSTOMER_REFUSED": "close_politely",
        }

        action = reason_fallbacks.get(
            reason_code,
            "close_politely",
        )

        confidence = 0.40

    return {
        "action": action,
        "language": language,
        "confidence": confidence,
        "requires_human": action == "no_reply",
        "required_fields": (
            ["line1", "landmark", "pincode"]
            if action == "address_update"
            else []
        ),
    }
