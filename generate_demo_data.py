import random
from datetime import datetime, timedelta
from elasticsearch import Elasticsearch, helpers

# -----------------------------
# Connect to Elasticsearch
# -----------------------------
es = Elasticsearch(
    ["https://c8ee1693a4ac48ca8423860991b7a328.us-central1.gcp.cloud.es.io:443"],
    api_key="UGgtbGdwa0JMZDZrWFIwUExrSms6M1ZTSWhVdGUtQ0dKZXY4SnpzTWJUdw==",
    verify_certs=True
)

INDEX_NAME = "securityevents"

# -----------------------------
# Value pools with correlations
# -----------------------------
event_services = {
    "authentication_failure": ["database", "ssh", "webserver"],
    "authentication_success": ["database", "ssh", "webserver"],
    "process_crash": ["windows", "linux"],
    "file_access": ["linux", "windows"]
}

user_roles = {
    "guest": ["authentication_failure"],
    "admin": ["authentication_success", "authentication_failure"],
    "root": ["authentication_success", "authentication_failure"],
    "system": ["process_crash"],
    "user1": ["file_access", "authentication_success", "authentication_failure"],
    "user2": ["file_access", "authentication_success", "authentication_failure"]
}

# -----------------------------
# Generate realistic timestamp
# -----------------------------
def random_timestamp():
    now = datetime.utcnow()
    days_back = random.randint(0, 30)
    base = now - timedelta(days=days_back)
    # More events during working hours (9–18h UTC)
    hour = random.choice([*range(9, 19)] * 3 + [*range(0, 24)])
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    return base.replace(hour=hour, minute=minute, second=second).isoformat() + "Z"

# -----------------------------
# Generate logs
# -----------------------------
def generate_logs(n=1000):
    logs = []
    for _ in range(n):
        user = random.choice(list(user_roles.keys()))
        event_type = random.choice(user_roles[user])
        service = random.choice(event_services[event_type])
        log = {
            "event.type": event_type,
            "source.service": service,
            "user.name": user,
            "@timestamp": random_timestamp()
        }
        logs.append(log)
    return logs

# -----------------------------
# Main
# -----------------------------
def load_demo_data(n=2000):
    demo_data = generate_logs(n)
    actions = [{"_index": INDEX_NAME, "_source": doc} for doc in demo_data]
    helpers.bulk(es, actions)
    print(f"Inserted {len(actions)} realistic demo documents into index '{INDEX_NAME}'")

if __name__ == "__main__":
    load_demo_data(5000)  # change number here for 1000, 2000, 5000
