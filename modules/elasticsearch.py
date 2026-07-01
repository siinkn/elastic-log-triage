import json
import os
import ssl
import sys
import urllib.error
import urllib.request

from modules.utils import to_epoch_ms


def build_query(es, service, start_dt, end_dt, size):
    filters = [
        {
            "range": {
                es["timestamp_field"]: {
                    "gte": to_epoch_ms(start_dt),
                    "lte": to_epoch_ms(end_dt),
                    "format": "epoch_millis",
                }
            }
        }
    ]

    service_field = es.get("service_field")

    if service_field:
        filters.append(
            {
                "term": {
                    service_field: service
                }
            }
        )

    level_field = es.get("level_field")
    level_values = es.get("level_values") or []

    if level_field and level_values:
        filters.append(
            {
                "terms": {
                    level_field: level_values
                }
            }
        )

    return {
        "size": 0,
        "query": {
            "bool": {
                "filter": filters
            }
        },
        "aggs": {
            "top_errors": {
                "terms": {
                    "field": es["message_field"],
                    "size": size,
                }
            }
        },
    }


def es_search(es, index, body):
    url = (
        (os.environ.get("ES_URL") or es["url"]).rstrip("/")
        + f"/{index}/_search"
    )

    data = json.dumps(body).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
    )

    req.add_header("Content-Type", "application/json")

    api_key = os.environ.get("ES_API_KEY")
    user = os.environ.get("ES_USERNAME")
    pwd = os.environ.get("ES_PASSWORD")

    if api_key:
        req.add_header(
            "Authorization",
            f"ApiKey {api_key}",
        )

    elif user and pwd:
        import base64

        token = base64.b64encode(
            f"{user}:{pwd}".encode()
        ).decode()

        req.add_header(
            "Authorization",
            f"Basic {token}",
        )

    else:
        sys.exit(
            "No credentials. Set ES_API_KEY, or ES_USERNAME and ES_PASSWORD."
        )

    ctx = None

    if not es.get("verify_tls", True):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

    try:
        with urllib.request.urlopen(
            req,
            context=ctx,
            timeout=30,
        ) as resp:

            payload = json.loads(
                resp.read().decode("utf-8")
            )

    except urllib.error.HTTPError as e:
        sys.exit(
            f"Elasticsearch HTTP {e.code}: "
            f"{e.read().decode('utf-8', 'replace')[:500]}"
        )

    except urllib.error.URLError as e:
        sys.exit(
            f"Could not reach Elasticsearch: {e.reason}"
        )

    buckets = (
        payload
        .get("aggregations", {})
        .get("top_errors", {})
        .get("buckets", [])
    )

    return {
        bucket["key"]: bucket["doc_count"]
        for bucket in buckets
    }
