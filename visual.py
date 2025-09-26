
import pandas as pd
import matplotlib.pyplot as plt

# 1. Convert ES response -> Pandas DataFrame
def format_to_table(es_response):
    docs = [hit["_source"] for hit in es_response["hits"]["hits"]]
    df = pd.DataFrame(docs)

    # Keep only useful fields (adjust based on Wazuh schema)
    cols = ["@timestamp", "user", "srcip", "event.action", "rule.description"]
    df = df[[c for c in cols if c in df.columns]]

    return df


# 2. Plot top source IPs
def plot_failed_logins(df):
    if "srcip" not in df:
        print("⚠️ No 'srcip' field found in data.")
        return
    
    ip_counts = df["srcip"].value_counts().head(5)

    plt.figure(figsize=(6,4))
    ip_counts.plot(kind="bar", color="tomato")
    plt.title("Top 5 Source IPs (Failed Logins)")
    plt.xlabel("Source IP")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.show()


# 3. Plot logins over time (hourly)
def plot_over_time(df):
    if "@timestamp" not in df:
        print("⚠️ No '@timestamp' field found in data.")
        return
    
    df["@timestamp"] = pd.to_datetime(df["@timestamp"])
    timeline = df.groupby(df["@timestamp"].dt.hour).size()

    plt.figure(figsize=(8,4))
    timeline.plot(kind="line", marker="o", color="steelblue")
    plt.title("Failed Logins Over Time (Hourly)")
    plt.xlabel("Hour of Day")
    plt.ylabel("Count")
    plt.grid(True)
    plt.tight_layout()
    plt.show()


# 4. Generate simple summary
def summarize_results(df):
    total = len(df)
    users = df["user"].nunique() if "user" in df else 0
    ips = df["srcip"].nunique() if "srcip" in df else 0

    return f"📝 Found {total} failed logins involving {users} unique users from {ips} unique IPs."


# 4.1 Pie chart by user accounts
def plot_user_pie(df):
    if "user" not in df:
        print("⚠️ No 'user' field found in data.")
        return
    
    user_counts = df["user"].value_counts().head(5)  # top 5 users

    plt.figure(figsize=(6,6))
    user_counts.plot(
        kind="pie", 
        autopct="%1.1f%%", 
        startangle=90, 
        colormap="Set3"
    )
    plt.title("Top User Accounts Targeted (Failed Logins)")
    plt.ylabel("")  # hide y-label
    plt.tight_layout()
    plt.show()



# 5. Master function
def format_response(es_response):
    df = format_to_table(es_response)

    print("📊 Table Preview:")
    print(df.head())

    plot_failed_logins(df)
    plot_over_time(df)

    summary = summarize_results(df)
    print(summary)
