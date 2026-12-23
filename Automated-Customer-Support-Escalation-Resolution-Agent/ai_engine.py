import os
import re

try:
    from openai import OpenAI
except Exception:  # Optional dependency during local demos.
    OpenAI = None


ESCALATION_KEYWORDS = [
    "refund",
    "fraud",
    "legal",
    "hacked",
    "payment failed",
    "account blocked",
    "angry",
    "lawsuit",
    "stolen",
    "unauthorized",
]

NEGATIVE_WORDS = {
    "angry",
    "bad",
    "broken",
    "cancel",
    "cheated",
    "failed",
    "fraud",
    "hacked",
    "hate",
    "legal",
    "lost",
    "negative",
    "refund",
    "terrible",
    "urgent",
    "worst",
}

POSITIVE_WORDS = {"thanks", "good", "great", "resolved", "helpful", "working", "happy"}


def _clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def detect_intent(text, category="General"):
    content = f"{category} {_clean(text)}".lower()
    rules = {
        "billing_refund": ["refund", "charged", "deducted", "invoice", "billing", "payment failed"],
        "security_risk": ["fraud", "hacked", "unauthorized", "stolen", "otp", "account blocked"],
        "technical_issue": ["bug", "error", "crash", "not working", "reset", "login"],
        "service_request": ["change", "update", "request", "activate", "deactivate"],
        "legal_compliance": ["legal", "lawsuit", "consumer court", "notice"],
    }
    for intent, keywords in rules.items():
        if any(word in content for word in keywords):
            return intent
    return "general_support"


def analyze_sentiment(text):
    words = set(re.findall(r"[a-zA-Z']+", _clean(text).lower()))
    negative = len(words & NEGATIVE_WORDS)
    positive = len(words & POSITIVE_WORDS)
    if negative >= positive + 1:
        return "Negative"
    if positive > negative:
        return "Positive"
    return "Neutral"


def predict_priority(text, selected_priority="Medium"):
    content = _clean(text).lower()
    score = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}.get(selected_priority, 2)
    if any(keyword in content for keyword in ESCALATION_KEYWORDS):
        score += 2
    if any(word in content for word in ["urgent", "immediately", "asap", "critical"]):
        score += 1
    if analyze_sentiment(content) == "Negative":
        score += 1
    if score >= 5:
        return "Critical"
    if score == 4:
        return "High"
    if score == 3:
        return "Medium"
    return "Low"


def generate_auto_response(subject, description, intent, priority):
    if os.getenv("OPENAI_API_KEY") and OpenAI:
        try:
            client = OpenAI()
            prompt = (
                "Write a concise, empathetic customer support response. "
                f"Subject: {subject}. Complaint: {description}. Intent: {intent}. Priority: {priority}."
            )
            result = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=160,
            )
            return result.choices[0].message.content.strip()
        except Exception:
            pass

    response_map = {
        "billing_refund": "I understand the payment issue is frustrating. Please share or verify your transaction ID; our billing team will check the gateway status and refund eligibility.",
        "security_risk": "Your account safety is our priority. Please change your password, avoid sharing OTPs, and wait while we escalate this to the security team.",
        "technical_issue": "Thanks for reporting this. Try refreshing, clearing cache, or using a fresh reset link while our support team reviews the issue.",
        "legal_compliance": "We have marked this as a sensitive complaint and will route it to a senior support member for careful handling.",
    }
    return response_map.get(intent, "Thank you for contacting support. We have logged your complaint and will keep you updated.")


def suggest_solution(intent, category):
    suggestions = {
        "billing_refund": "Check payment gateway logs, verify transaction ID, reconcile ledger, and start refund if duplicate or failed debit is confirmed.",
        "security_risk": "Lock risky sessions, force password reset, review login history, and assign a security support agent.",
        "technical_issue": "Reproduce the issue, check recent deployments, collect browser/device details, and provide workaround.",
        "service_request": "Validate customer identity, confirm requested change, and update account workflow.",
        "legal_compliance": "Escalate to senior support, preserve records, and respond with approved compliance language.",
    }
    return suggestions.get(intent, f"Route to {category} queue, review complaint context, and provide customer-specific resolution steps.")


def ai_chat_reply(message, complaint):
    intent = detect_intent(message, complaint["category"])
    sentiment = analyze_sentiment(message)
    priority = predict_priority(message, complaint["priority"])
    response = generate_auto_response(complaint["subject"], message, intent, priority)
    return {
        "intent": intent,
        "sentiment": sentiment,
        "priority": priority,
        "response": response,
        "solution": suggest_solution(intent, complaint["category"]),
    }
