#!/usr/bin/env python3
"""Validate the AI dashboard and optionally smoke-test its real PromQL queries."""

import argparse
import json
import math
from pathlib import Path
import time
import urllib.parse
import urllib.request


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prometheus-url", help="Existing Prometheus, e.g. http://127.0.0.1:9090")
    args = parser.parse_args()
    dashboard = json.loads(
        Path(__file__).with_name("ai-infrastructure.json").read_text(),
        object_pairs_hook=unique_keys,
    )
    require(dashboard["uid"] == "ai-infrastructure", "Unexpected dashboard UID")
    panels = dashboard["panels"]
    require(len({p["id"] for p in panels}) == len(panels), "Duplicate panel IDs")
    rectangles = []
    queries = {}
    datasource = {"type": "prometheus", "uid": "prometheus"}
    for panel in panels:
        pos = panel["gridPos"]
        x, y, w, h = (pos[k] for k in ("x", "y", "w", "h"))
        require(0 <= x < x + w <= 24 and y >= 0 and h > 0, "Invalid panel grid")
        for ox, oy, ow, oh in rectangles:
            require(not (x < ox + ow and ox < x + w and y < oy + oh and oy < y + h),
                    f"Overlapping panel: {panel['title']}")
        rectangles.append((x, y, w, h))
        targets = panel.get("targets", [])
        require(len({t["refId"] for t in targets}) == len(targets), "Duplicate query refIds")
        for target in targets:
            require(panel["datasource"] == target["datasource"] == datasource,
                    "Unexpected datasource reference")
            expr = target["expr"].replace("$__rate_interval", "2m")
            require("$" not in expr, "Unresolved query variable")
            require("or vector(0)" not in expr, "Synthetic zero fallback")
            queries[expr] = queries.get(expr, False) or target["range"]
    print(f"JSON structure: {len(panels)} panels, {len(queries)} distinct PromQL expressions; valid grid and references.")
    if not args.prometheus_url:
        print("Live PromQL checks skipped; supply --prometheus-url to run them.")
        return

    def request(endpoint, params):
        url = args.prometheus_url.rstrip("/") + "/api/v1/" + endpoint
        url += "?" + urllib.parse.urlencode(params)
        with urllib.request.urlopen(url, timeout=30) as response:
            data = json.load(response)
        require(data.get("status") == "success", "Prometheus query failed")
        require(not data.get("warnings") and not data.get("infos"),
                f"Prometheus query annotations: {data.get('warnings', data.get('infos'))}")
        return data["data"]["result"]

    def finite(result, expr):
        require(bool(result), f"Missing data for: {expr}")
        for series in result:
            samples = series.get("values", [series["value"]] if "value" in series else [])
            require(bool(samples), f"Missing samples for: {expr}")
            require(all(math.isfinite(float(sample[1])) for sample in samples),
                    f"Non-finite samples for: {expr}")

    now = time.time()
    ranges = 0
    absent = 0
    for expr, historical in queries.items():
        finite(request("query", {"query": expr, "time": now}), expr)
        if historical:
            finite(request("query_range", {
                "query": expr, "start": now - 900, "end": now, "step": 30,
            }), expr)
            ranges += 1
        if 'namespace="ai"' in expr:
            empty = expr.replace('namespace="ai"', 'namespace="ai-dashboard-validation-absent"')
            require(not request("query", {"query": empty}), "Missing AI data was synthesized")
            absent += 1
        if " and on (job, instance) " in expr:
            stale = expr.replace("< 60", "< 0")
            require(not request("query", {"query": stale}), "Stale GPU readings were not hidden")
            absent += 1
    print(f"PromQL: {len(queries)} instant and {ranges} 15-minute range queries returned finite data.")
    print(f"Missing/stale-data checks: {absent} returned empty results without zero-fill.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError) as error:
        raise SystemExit(str(error)) from error
