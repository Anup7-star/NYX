'''import json
import re
import sys
import os
import pandas as pd
import webbrowser
from transformers import T5Tokenizer, T5ForConditionalGeneration
from elasticsearch import Elasticsearch
from datetime import datetime

# -----------------------------
# Load model
# -----------------------------
model_path = "./model"
tokenizer = T5Tokenizer.from_pretrained(model_path)
model = T5ForConditionalGeneration.from_pretrained(model_path)

# -----------------------------
# Elasticsearch connection
# -----------------------------
es = Elasticsearch(
    ["https://c8ee1693a4ac48ca8423860991b7a328.us-central1.gcp.cloud.es.io:443"],
    api_key="UGgtbGdwa0JMZDZrWFIwUExrSms6M1ZTSWhVdGUtQ0dKZXY4SnpzTWJUdw==",
    verify_certs=True
)

# -----------------------------
# Alias map for normalization
# -----------------------------
ALIAS_MAP = {
    "failed login": {"event.type": "authentication_failure"},
    "authentication failure": {"event.type": "authentication_failure"},
    "database": {"source.service": "database"},
    "guest": {"user.name": "guest"},
    "admin": {"user.name": "admin"}
}

def normalize_filters(query: str, filters: dict) -> dict:
    norm = {}
    for k, v in filters.items():
        if k in ["event.type", "source.service", "user.name"]:
            norm[k] = v
    q_lower = query.lower()
    for key, mapping in ALIAS_MAP.items():
        if key in q_lower:
            norm.update(mapping)
    if "failed login" in q_lower and "user.name" not in norm:
        norm["user.name"] = "guest"
    return norm

# -----------------------------
# JSON → DSL
# -----------------------------
def json_to_dsl(prediction):
    must_clauses = []
    filters = prediction.get("filters", {})

    for field, value in filters.items():
        must_clauses.append({"match": {field: value}})

    if "time_range" in prediction:
        time_range = prediction["time_range"]
        if isinstance(time_range, dict):
            must_clauses.append({"range": {"@timestamp": time_range}})
        else:
            must_clauses.append({"range": {"@timestamp": {"gte": time_range}}})

    return {"query": {"bool": {"must": must_clauses}}}

# -----------------------------
# Robust JSON repair
# -----------------------------
def repair_and_parse(prediction_str: str) -> dict:
    try:
        return json.loads(prediction_str)
    except Exception:
        pairs = re.findall(r'"?([a-zA-Z0-9_.]+)"?\s*:\s*"([^"]+)"', prediction_str)
        intent, filters, time_range = "search_logs", {}, "now-24h"
        for k, v in pairs:
            if k == "intent":
                intent = v
            elif k == "time_range":
                time_range = v
            else:
                filters[k] = v
        return {"intent": intent, "filters": filters, "time_range": time_range}

# -----------------------------
# Run DSL query
# -----------------------------
def run_dsl_query(index_name, dsl_query):
    try:
        response = es.search(index=index_name, body=dsl_query, size=50)
        return response.get("hits", {}).get("hits", [])
    except Exception as e:
        print("Error executing query:", e)
        return None

# -----------------------------
# Show results in styled HTML Table
# -----------------------------
def show_results_in_table(results):
    data = [hit["_source"] for hit in results]
    if not data:
        print("No results to display")
        return

    df = pd.DataFrame(data)

    # Apply cool styling
    styled = (
        df.style.set_table_styles([
            {"selector": "thead th",
             "props": [("background-color", "#2C3E50"),
                       ("color", "white"),
                       ("font-weight", "bold"),
                       ("text-align", "center")]},
            {"selector": "tbody tr:nth-child(even)",
             "props": [("background-color", "#f2f2f2")]},
            {"selector": "tbody tr:hover",
             "props": [("background-color", "#D6EAF8")]}
        ])
        .set_properties(**{"text-align": "center", "padding": "8px"})
        .set_table_attributes('class="styled-table"')
    )

    # Timestamped filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"results_{timestamp}.html"
    styled.to_html(filename)

    # macOS fix: force open with "open"
    try:
        if sys.platform == "darwin":
            os.system(f"open {filename}")
        else:
            webbrowser.open_new_tab(filename)
    except Exception as e:
        print("Could not auto-open browser:", e)

    print(f"Results also written to {filename}")

# -----------------------------
# Run model for a query
# -----------------------------
def run_model(query):
    input_text = f"""
Convert the following natural language query into JSON.

Natural language query:
{query}

Expected JSON format:
{{
  "intent": "search_logs",
  "filters": {{
    "event.type": "...",
    "source.service": "...",
    "user.name": "..."
  }},
  "time_range": "now-7d/d"
}}
"""
    inputs = tokenizer(input_text.strip(), return_tensors="pt")
    outputs = model.generate(**inputs, max_length=256)
    prediction_str = tokenizer.decode(outputs[0], skip_special_tokens=True)
    parsed = repair_and_parse(prediction_str)

    parsed["filters"] = normalize_filters(query, parsed.get("filters", {}))

    q_lower = query.lower()
    if "last 7 days" in q_lower or "last week" in q_lower:
        parsed["time_range"] = "now-7d/d"
    elif "last 24 hours" in q_lower or "yesterday" in q_lower:
        parsed["time_range"] = "now-24h"
    elif "last month" in q_lower:
        parsed["time_range"] = "now-30d/d"

    return parsed

# -----------------------------
# CLI mode
# -----------------------------
if __name__ == "__main__":
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        prediction = run_model(query)
        print(json.dumps(prediction, indent=2))
        sys.exit()

    while True:
        query = input("Ask me a security query: ")
        if query.lower() in ["exit", "quit"]:
            break
        prediction = run_model(query)
        print("\n Parsed JSON:\n", json.dumps(prediction, indent=2))
        dsl_query = json_to_dsl(prediction)
        print("\n DSL Query:\n", json.dumps(dsl_query, indent=2))
        results = run_dsl_query("securityevents", dsl_query)
        print("\n Elasticsearch Results:")
        if results:
            for hit in results[:5]:  # preview first 5 in terminal
                print(json.dumps(hit["_source"], indent=2))
            show_results_in_table(results)  # full styled results in browser
        else:
            print("No results found.")
'''

'''import json
import re
import sys
import os
import pandas as pd
import webbrowser
from transformers import T5Tokenizer, T5ForConditionalGeneration
from elasticsearch import Elasticsearch
from datetime import datetime

# -----------------------------
# Load NL→JSON model
# -----------------------------
model_path = "./model"
tokenizer = T5Tokenizer.from_pretrained(model_path)
nlp_model = T5ForConditionalGeneration.from_pretrained(model_path)  # renamed variable for clarity

# -----------------------------
# Elasticsearch connection
# -----------------------------
es = Elasticsearch(
    ["https://YOUR-ENDPOINT-HERE:443"],
    api_key="YOUR-API-KEY-HERE",
    verify_certs=True
)

# -----------------------------
# Alias map for normalization
# -----------------------------
ALIAS_MAP = {
    "failed login": {"event.type": "authentication_failure"},
    "authentication failure": {"event.type": "authentication_failure"},
    "database": {"source.service": "database"},
    "guest": {"user.name": "guest"},
    "admin": {"user.name": "admin"}
}

def normalize_filters(query: str, filters: dict) -> dict:
    norm = {}
    for k, v in filters.items():
        if k in ["event.type", "source.service", "user.name"]:
            norm[k] = v
    q_lower = query.lower()
    for key, mapping in ALIAS_MAP.items():
        if key in q_lower:
            norm.update(mapping)
    if "failed login" in q_lower and "user.name" not in norm:
        norm["user.name"] = "guest"
    return norm

# -----------------------------
# JSON → DSL
# -----------------------------
def json_to_dsl(prediction_json):
    must_clauses = []
    filters = prediction_json.get("filters", {})

    for field, value in filters.items():
        must_clauses.append({"match": {field: value}})

    if "time_range" in prediction_json:
        time_range = prediction_json["time_range"]
        if isinstance(time_range, dict):
            must_clauses.append({"range": {"@timestamp": time_range}})
        else:
            must_clauses.append({"range": {"@timestamp": {"gte": time_range}}})

    return {"query": {"bool": {"must": must_clauses}}}

# -----------------------------
# Repair & parse model JSON
# -----------------------------
def repair_and_parse(prediction_str: str) -> dict:
    try:
        return json.loads(prediction_str)
    except Exception:
        pairs = re.findall(r'"?([a-zA-Z0-9_.]+)"?\s*:\s*"([^"]+)"', prediction_str)
        intent, filters, time_range = "search_logs", {}, "now-24h"
        for k, v in pairs:
            if k == "intent":
                intent = v
            elif k == "time_range":
                time_range = v
            else:
                filters[k] = v
        return {"intent": intent, "filters": filters, "time_range": time_range}

# -----------------------------
# Run DSL query
# -----------------------------
def run_dsl_query(index_name, dsl_query):
    try:
        response = es.search(index=index_name, body=dsl_query, size=50)
        return response.get("hits", {}).get("hits", [])
    except Exception as e:
        print("Error executing query:", e)
        return None

# -----------------------------
# Display HTML table
# -----------------------------
def show_results_in_table(results):
    data = [hit["_source"] for hit in results]
    if not data:
        print("No results to display")
        return

    df = pd.DataFrame(data)
    styled = (
        df.style.set_table_styles([
            {"selector": "thead th",
             "props": [("background-color", "#2C3E50"),
                       ("color", "white"),
                       ("font-weight", "bold"),
                       ("text-align", "center")]},
            {"selector": "tbody tr:nth-child(even)",
             "props": [("background-color", "#f2f2f2")]},
            {"selector": "tbody tr:hover",
             "props": [("background-color", "#D6EAF8")]}
        ])
        .set_properties(**{"text-align": "center", "padding": "8px"})
        .set_table_attributes('class="styled-table"')
    )
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"results_{timestamp}.html"
    styled.to_html(filename)
    try:
        if sys.platform == "darwin":
            os.system(f"open {filename}")
        else:
            webbrowser.open_new_tab(filename)
    except Exception as e:
        print("Could not auto-open browser:", e)
    print(f"Results also written to {filename}")

# -----------------------------
# Aggregate & summary
# -----------------------------
def aggregate_logs(results):
    if not results:
        return {}
    data = [hit["_source"] for hit in results]
    df = pd.DataFrame(data)
    event_counts = df['event.type'].value_counts().to_dict()
    success_per_user = df[df['event.type'] == 'authentication_success']['user.name'].value_counts().to_dict()
    failure_per_user = df[df['event.type'] == 'authentication_failure']['user.name'].value_counts().to_dict()
    return {
        "event_counts": event_counts,
        "success_per_user": success_per_user,
        "failure_per_user": failure_per_user
    }

def logs_to_summary(aggregates):
    if not aggregates:
        return "No results found."
    summary = "🔹 Security Event Summary:\n"
    for evt, count in aggregates.get("event_counts", {}).items():
        summary += f"- {evt.replace('_',' ').title()}: {count}\n"
    if aggregates.get("success_per_user"):
        summary += "\nAuthentication Successes:\n"
        for u, c in aggregates["success_per_user"].items():
            summary += f"  - {u}: {c}\n"
    if aggregates.get("failure_per_user"):
        summary += "\nAuthentication Failures:\n"
        for u, c in aggregates["failure_per_user"].items():
            summary += f"  - {u}: {c}\n"
    return summary

# -----------------------------
# Run model
# -----------------------------
def run_model(query):
    input_text = f"""
Convert the following natural language query into JSON.

Natural language query:
{query}

Expected JSON format:
{{
  "intent": "search_logs",
  "filters": {{
    "event.type": "...",
    "source.service": "...",
    "user.name": "..."
  }},
  "time_range": "now-7d/d"
}}
"""
    inputs = tokenizer(input_text.strip(), return_tensors="pt")
    outputs = nlp_model.generate(**inputs, max_length=256)
    prediction_str = tokenizer.decode(outputs[0], skip_special_tokens=True)
    parsed_json = repair_and_parse(prediction_str)
    parsed_json["filters"] = normalize_filters(query, parsed_json.get("filters", {}))

    q_lower = query.lower()
    if "last 7 days" in q_lower or "last week" in q_lower:
        parsed_json["time_range"] = "now-7d/d"
    elif "last 24 hours" in q_lower or "yesterday" in q_lower:
        parsed_json["time_range"] = "now-24h"
    elif "last month" in q_lower:
        parsed_json["time_range"] = "now-30d/d"

    return parsed_json

# -----------------------------
# CLI mode
# -----------------------------
if __name__ == "__main__":
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        parsed_json = run_model(query)
        print(json.dumps(parsed_json, indent=2))
        sys.exit()

    while True:
        query = input("Ask me a security query: ")
        if query.lower() in ["exit", "quit"]:
            break
        parsed_json = run_model(query)
        print("\nParsed JSON:\n", json.dumps(parsed_json, indent=2))
        dsl_query = json_to_dsl(parsed_json)
        print("\nDSL Query:\n", json.dumps(dsl_query, indent=2))
        results = run_dsl_query("securityevents", dsl_query)
        print("\nElasticsearch Results:")
        if results:
            for hit in results[:5]:
                print(json.dumps(hit["_source"], indent=2))
            show_results_in_table(results)
            aggregates = aggregate_logs(results)
            summary_text = logs_to_summary(aggregates)
            print("\n📊 NLP Summary:\n", summary_text)
        else:
            print("No results found.")
'''


import json
import re
import sys
import os
from transformers import T5Tokenizer, T5ForConditionalGeneration
from elasticsearch import Elasticsearch

# -----------------------------
# Load model
# -----------------------------
model_path = "./model"
tokenizer = T5Tokenizer.from_pretrained(model_path)
model = T5ForConditionalGeneration.from_pretrained(model_path)

# -----------------------------
# Elasticsearch connection
# -----------------------------
es = Elasticsearch(
    ["https://c8ee1693a4ac48ca8423860991b7a328.us-central1.gcp.cloud.es.io:443"],
    api_key="UGgtbGdwa0JMZDZrWFIwUExrSms6M1ZTSWhVdGUtQ0dKZXY4SnpzTWJUdw==",
    verify_certs=True
)

# -----------------------------
# Alias map for normalization
# -----------------------------
ALIAS_MAP = {
    "failed login": {"event.type": "authentication_failure"},
    "authentication failure": {"event.type": "authentication_failure"},
    "database": {"source.service": "database"},
    "guest": {"user.name": "guest"},
    "admin": {"user.name": "admin"}
}

def normalize_filters(query: str, filters: dict) -> dict:
    norm = {}
    for k, v in filters.items():
        if k in ["event.type", "source.service", "user.name"]:
            norm[k] = v
    q_lower = query.lower()
    for key, mapping in ALIAS_MAP.items():
        if key in q_lower:
            norm.update(mapping)
    if "failed login" in q_lower and "user.name" not in norm:
        norm["user.name"] = "guest"
    return norm

# -----------------------------
# JSON → DSL
# -----------------------------
def json_to_dsl(prediction):
    must_clauses = []
    filters = prediction.get("filters", {})

    for field, value in filters.items():
        must_clauses.append({"match": {field: value}})

    if "time_range" in prediction:
        time_range = prediction["time_range"]
        if isinstance(time_range, dict):
            must_clauses.append({"range": {"@timestamp": time_range}})
        else:
            must_clauses.append({"range": {"@timestamp": {"gte": time_range}}})

    return {"query": {"bool": {"must": must_clauses}}}

# -----------------------------
# Robust JSON repair
# -----------------------------
def repair_and_parse(prediction_str: str) -> dict:
    try:
        return json.loads(prediction_str)
    except Exception:
        pairs = re.findall(r'"?([a-zA-Z0-9_.]+)"?\s*:\s*"([^"]+)"', prediction_str)
        intent, filters, time_range = "search_logs", {}, "now-24h"
        for k, v in pairs:
            if k == "intent":
                intent = v
            elif k == "time_range":
                time_range = v
            else:
                filters[k] = v
        return {"intent": intent, "filters": filters, "time_range": time_range}

# -----------------------------
# Run DSL query
# -----------------------------
def run_dsl_query(index_name, dsl_query):
    try:
        response = es.search(index=index_name, body=dsl_query, size=50)
        return response.get("hits", {}).get("hits", [])
    except Exception as e:
        print("Error executing query:", e)
        return None

# -----------------------------
# Save results as JSON
# -----------------------------
def save_results_json(results, filename="results.json"):
    data = [hit["_source"] for hit in results]
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)
    print(f"Results written to {filename}")

# -----------------------------
# Run model for a query
# -----------------------------
def run_model(query):
    input_text = f"""
Convert the following natural language query into JSON.

Natural language query:
{query}

Expected JSON format:
{{
  "intent": "search_logs",
  "filters": {{
    "event.type": "...",
    "source.service": "...",
    "user.name": "..."
  }},
  "time_range": "now-7d/d"
}}
"""
    inputs = tokenizer(input_text.strip(), return_tensors="pt")
    outputs = model.generate(**inputs, max_length=256)
    prediction_str = tokenizer.decode(outputs[0], skip_special_tokens=True)
    parsed = repair_and_parse(prediction_str)

    parsed["filters"] = normalize_filters(query, parsed.get("filters", {}))

    q_lower = query.lower()
    if "last 7 days" in q_lower or "last week" in q_lower:
        parsed["time_range"] = "now-7d/d"
    elif "last 24 hours" in q_lower or "yesterday" in q_lower:
        parsed["time_range"] = "now-24h"
    elif "last month" in q_lower:
        parsed["time_range"] = "now-30d/d"

    return parsed

# -----------------------------
# CLI mode
# -----------------------------
if __name__ == "__main__":
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        prediction = run_model(query)
        print(json.dumps(prediction, indent=2))
        sys.exit()

    while True:
        query = input("Ask me a security query: ")
        if query.lower() in ["exit", "quit"]:
            break
        prediction = run_model(query)
        print("\n Parsed JSON:\n", json.dumps(prediction, indent=2))
        dsl_query = json_to_dsl(prediction)
        print("\n DSL Query:\n", json.dumps(dsl_query, indent=2))
        results = run_dsl_query("securityevents", dsl_query)
        print("\n Elasticsearch Results:")
        if results:
            for hit in results[:5]:  # preview first 5 in terminal
                print(json.dumps(hit["_source"], indent=2))
            save_results_json(results)  # full results to JSON file
        else:
            print("No results found.")
