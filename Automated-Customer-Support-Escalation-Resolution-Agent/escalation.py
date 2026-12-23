from ai_engine import ESCALATION_KEYWORDS


def should_escalate(description, sentiment, priority, ai_reply_count):
    text = (description or "").lower()
    reasons = []

    if "angry" in text or sentiment == "Negative":
        reasons.append("Customer is angry or sentiment is negative")
    if ai_reply_count >= 2:
        reasons.append("Issue remains unresolved after 2 AI replies")
    if priority in {"High", "Critical"}:
        reasons.append(f"Priority is {priority}")

    keyword_hits = [word for word in ESCALATION_KEYWORDS if word in text]
    if keyword_hits:
        reasons.append("Sensitive keyword(s): " + ", ".join(keyword_hits))

    return bool(reasons), "; ".join(reasons)
