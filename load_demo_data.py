import json
from elasticsearch import Elasticsearch, helpers

# Connect to Elasticsearch
es = Elasticsearch(
    ["https://c8ee1693a4ac48ca8423860991b7a328.us-central1.gcp.cloud.es.io:443"],
    api_key="UGgtbGdwa0JMZDZrWFIwUExrSms6M1ZTSWhVdGUtQ0dKZXY4SnpzTWJUdw==",
    verify_certs=True
)

# Index name
INDEX_NAME = "securityevents"

# Load demo data
with open("demo_data.json") as f:
    demo_data = json.load(f)

# Prepare bulk actions
actions = [
    {"_index": INDEX_NAME, "_source": doc}
    for doc in demo_data
]

# Push data to Elasticsearch
helpers.bulk(es, actions)
print(f"Inserted {len(actions)} demo documents into index '{INDEX_NAME}'")
