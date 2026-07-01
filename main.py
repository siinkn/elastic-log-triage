#!/usr/bin/env python3

import argparse
import json
import sys

from modules.utils import (
    load_config,
    get_tz,
    resolve_windows,
)

from modules.elasticsearch import (
    build_query,
    es_search,
)

from modules.analyzer import (
    compare_windows,
)


def main():
    p = argparse.ArgumentParser()

    p.add_argument("--config", required=True)
    p.add_argument("--service", required=True)

    p.add_argument("--current-start")
    p.add_argument("--current-end")

    p.add_argument("--prior-start")
    p.add_argument("--prior-end")

    args = p.parse_args()

    cfg = load_config(args.config)

    es = cfg["elasticsearch"]
    th = cfg.get("threshold", {})

    tz = get_tz(
        es.get("timezone", "UTC")
    )

    services = cfg.get("services", {})

    index = services.get(args.service)

    if not index:
        sys.exit(
            f"Unknown service '{args.service}'. Available services: {list(services.keys())}"
        )

    mode, (cs, ce), (ps, pe) = resolve_windows(
        args,
        cfg,
        tz,
    )

    size = int(
        es.get("top_n", 25)
    )

    current = es_search(
        es,
        index,
        build_query(
            es,
            args.service,
            cs,
            ce,
            size,
        ),
    )

    prior = es_search(
        es,
        index,
        build_query(
            es,
            args.service,
            ps,
            pe,
            size,
        ),
    )

    out = compare_windows(
        service=args.service,
        mode=mode,
        cs=cs,
        ce=ce,
        ps=ps,
        pe=pe,
        current=current,
        prior=prior,
        th=th,
    )

    print(
        json.dumps(
            out,
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
