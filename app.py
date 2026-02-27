from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional
import joblib
import time
import uuid

app = FastAPI(title="Intelligent Notification Prioritization Engine")

# -----------------------------
# Load ML Model
# -----------------------------
try:
    model = joblib.load("model.pkl")
except:
    model = None  # fallback if model not available

# -----------------------------
# In-memory Stores
# -----------------------------
duplicate_store = {}  # key -> timestamp
audit_log = {}        # event_id -> decision details

metrics = {
    "total_processed": 0,
    "now": 0,
    "later": 0,
    "never": 0
}

DUPLICATE_WINDOW_SECONDS = 60
FATIGUE_THRESHOLD = 5

# -----------------------------
# Request Schema
# -----------------------------
class NotificationEvent(BaseModel):
    user_id: str
    event_type: str
    message: str
    priority_hint: Optional[str] = None
    channel: Optional[str] = None
    notifications_last_hour: int = 0
    dedupe_key: Optional[str] = None


# -----------------------------
# Health Endpoint
# -----------------------------
@app.get("/")
def home():
    return {"message": "Notification Prioritization Engine Running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# -----------------------------
# Metrics Endpoint
# -----------------------------
@app.get("/metrics")
def get_metrics():
    return metrics


# -----------------------------
# Audit Endpoint
# -----------------------------
@app.get("/audit/{event_id}")
def get_audit(event_id: str):
    if event_id in audit_log:
        return audit_log[event_id]
    return {"error": "Event not found"}


# -----------------------------
# Main Evaluation Endpoint
# -----------------------------
@app.post("/evaluate")
def evaluate(event: NotificationEvent):

    explanation = []
    current_time = time.time()

    # Generate Event ID
    event_id = str(uuid.uuid4())

    # -------------------------
    # 1. Critical Override
    # -------------------------
    if event.event_type == "security_alert":
        decision = "Now"
        probability = 1.0
        explanation.append("Critical security alert override")

        return finalize_response(event_id, decision, probability, explanation)

    # -------------------------
    # 2. Duplicate Detection
    # -------------------------
    key = event.dedupe_key or f"{event.user_id}:{event.event_type}:{event.message}"

    if key in duplicate_store:
        if current_time - duplicate_store[key] < DUPLICATE_WINDOW_SECONDS:
            decision = "Never"
            probability = 0.0
            explanation.append("Duplicate notification detected within 60s window")
            return finalize_response(event_id, decision, probability, explanation)

    duplicate_store[key] = current_time

    # -------------------------
    # 3. Feature Engineering
    # -------------------------
    is_promotion = 1 if event.event_type == "promotion" else 0
    priority_high = 1 if event.priority_hint == "high" else 0

    features = [[
        event.notifications_last_hour,
        is_promotion,
        priority_high
    ]]

    # -------------------------
    # 4. ML Prediction
    # -------------------------
    try:
        if model:
            probability = model.predict_proba(features)[0][1]
            explanation.append("ML engagement prediction applied")
        else:
            raise Exception("Model not loaded")
    except:
        probability = 0.5
        explanation.append("ML unavailable - fallback probability used")

    explanation.append(f"Engagement probability = {round(probability, 2)}")

    # -------------------------
    # 5. Classification
    # -------------------------
    if probability > 0.75:
        decision = "Now"
    elif probability > 0.4:
        decision = "Later"
    else:
        decision = "Never"

    # -------------------------
    # 6. Alert Fatigue Enforcement
    # -------------------------
    if event.notifications_last_hour > FATIGUE_THRESHOLD:
        explanation.append("High notification frequency detected")

        if event.event_type == "promotion":
            decision = "Never"
            explanation.append("Promotion suppressed due to alert fatigue")

        elif decision == "Now":
            decision = "Later"
            explanation.append("Decision downgraded due to alert fatigue")

    return finalize_response(event_id, decision, probability, explanation)


# -----------------------------
# Helper Function
# -----------------------------
def finalize_response(event_id, decision, probability, explanation):

    # Update metrics
    metrics["total_processed"] += 1
    metrics[decision.lower()] += 1

    # Store audit log
    audit_log[event_id] = {
        "decision": decision,
        "engagement_probability": round(probability, 2),
        "explanation": explanation
    }

    return {
        "event_id": event_id,
        "decision": decision,
        "engagement_probability": round(probability, 2),
        "explanation": explanation
    }