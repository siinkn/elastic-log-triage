# 📊 Elastic Log Triage

A lightweight tool for detecting **log anomalies in Elasticsearch** by comparing two time windows (incident vs baseline).

---

## 🚨 Problem

During incidents, engineers need to quickly answer:

- What errors appeared during the incident?
- What changed compared to normal behavior?
- Which errors are new or increased?

Doing this manually in Kibana is slow and error-prone.

---

## 💡 Solution

This tool automatically:

- Queries Elasticsearch logs
- Compares two time windows
- Groups logs by message pattern
- Detects:
  - 🆕 New errors
  - 📈 Increasing errors
  - 🧯 Stable errors
  - ✅ Resolved errors

---

## 📋 Requirements

- Python 3.9+
- Elasticsearch 7.x or later
- Access to Elasticsearch (API Key or Username/Password)

### Install dependencies

```bash
pip install -r requirements.txt
```

---

## ⚙️ How it works

1. Fetch logs from Elasticsearch using a Terms Aggregation.
2. Compare two time windows (current vs. prior).
3. Group identical log messages.
4. Detect:
   - New errors
   - Significant increases
   - Stable errors
   - Resolved errors
5. Generate a JSON report summarizing the findings.

---

## ▶️ Usage

```bash
python3 main.py \
  --config config.yaml \
  --service <service> \
  --current-start "<start_time>" \
  --current-end "<end_time>" \
  --prior-start "<start_time>" \
  --prior-end "<end_time>"
```

---

## 📤 Output

```json
{
  "new_errors": [],
  "recurring_significant": [],
  "suppressed": {},
  "totals": {}
}
```

---

## 🧠 Core Idea

> Compare log distributions across time to detect incidents automatically.

---

## ⚠️ Limitations

- Exact string matching (no semantic grouping)
- Depends on Elasticsearch Top-N aggregation
- No machine learning-based clustering
