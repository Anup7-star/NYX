import random
import json

# -----------------------------
# Entities
# -----------------------------
event_types = {
    "failed login": "authentication_failure",
    "successful login": "authentication_success",
    "malware detected": "malware",
    "firewall blocked": "firewall_blocked",
    "IDS alert": "ids_alert",
    "data breach": "data_breach",
    "unauthorized access": "unauthorized_access",
    "vpn login failure": "vpn_failure",
    "file download": "file_download"
}

services = ["VPN", "email", "web", "database", "cloud", "server", "firewall"]
users = ["user1", "admin", "guest", "john_doe", "alice", "bob_smith"]
time_ranges = ["last 24 hours", "yesterday", "last 7 days", "last week", "last month", "last 3 days"]

# Templates
templates = [
    "Show all {event} events for {service} in the {time_range}",
    "List {event} from {service} during the {time_range}",
    "How many {event} occurred on {service} in the {time_range}?",
    "Give me {event} events for {user} on {service} in the {time_range}",
    "Filter {event} for {service} in {time_range}",
    "Retrieve {event} on {service} for {user} in {time_range}",
    "Display all {event} logs from {service} over {time_range}",
    "I want {event} entries for {service} for {user} in {time_range}"
]

# -----------------------------
# Time mapping for Elasticsearch
# -----------------------------
time_mapping = {
    "last 24 hours": "now-24h",
    "yesterday": "now-1d/d",
    "last 7 days": "now-7d/d",
    "last week": "now-7d/d",
    "last month": "now-30d/d",
    "last 3 days": "now-3d/d"
}

# -----------------------------
# Generate dataset
# -----------------------------
dataset = []
num_examples = 5000

for _ in range(num_examples):
    event_nl, event_field = random.choice(list(event_types.items()))
    service = random.choice(services)
    user = random.choice(users)
    time_range = random.choice(time_ranges)
    template = random.choice(templates)

    nl_query = template.format(event=event_nl, service=service, user=user, time_range=time_range)

    json_output = {
        "intent": "search_logs",
        "filters": {
            "event.type": event_field,
            "source.service": service,
            "user.name": user
        },
        "time_range": time_mapping[time_range]
    }

    dataset.append({"nl": nl_query, "json": json_output})

# Save as JSONL
with open("nyx_training_dataset.jsonl", "w") as f:
    for item in dataset:
        f.write(json.dumps(item) + "\n")

print(f"Dataset generated: nyx_training_dataset.jsonl ({num_examples} examples)")
