import subprocess
import json
from nlp import json_to_dsl, run_dsl_query

query = input("Ask me a security query: ")

# Run NLP model as subprocess (prints only JSON)
out = subprocess.check_output(["python", "nlp.py", query], text=True)
prediction = json.loads(out)

dsl_query = json_to_dsl(prediction)
print(" DSL Query:\n", json.dumps(dsl_query, indent=2))

results = run_dsl_query("securityevents", dsl_query)
print("\nElasticsearch Results:")
if results:
    for hit in results:
        print(json.dumps(hit["_source"], indent=2))
else:
    print("No results found.")
