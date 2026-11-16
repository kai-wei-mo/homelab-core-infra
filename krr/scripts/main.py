#!/usr/bin/env python3
import json
import math
import os
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from typing import Any, Optional
from zoneinfo import ZoneInfo

REPORT_PATH = "/report/krr.json"
HISTORY_HOURS = 336
CPU_REQ_STEP_M = 25
CPU_LIM_STEP_M = 50
MEM_REQ_STEP_MI = 50
MEM_LIM_STEP_MI = 100
DISCORD_CONTENT_LIMIT = 1900
MAX_SECTION_ITEMS = 5
SIGNIFICANT_INCREASE_RATIO = 0.5
HTTP_ATTEMPTS = 5
HTTP_BASE_DELAY_S = 1.5
DEFAULT_PUSHGATEWAY_URL = "http://krr-pushgateway.monitoring.svc:9091"
PUSHGATEWAY_JOB = "krr"

KRR_ARGS = [
    "python",
    "/app/krr.py",
    "simple",
    "--prometheus-url",
    "http://prometheus-kube-prometheus-prometheus.monitoring.svc:9090",
    "--history_duration",
    str(HISTORY_HOURS),
    "--namespace",
    ".*",
    "--selector",
    "rightsizing.chaewon.io/exclude!=true",
    "--formatter",
    "json",
    "--fileoutput",
    REPORT_PATH,
    "--logtostderr",
]


def ceil_to_step(value: float, step: float) -> float:
    if value <= 0:
        return step
    return math.ceil(value / step) * step


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def extract_value(node: Any) -> Any:
    if isinstance(node, dict) and "value" in node:
        return node["value"]
    return node


def parse_cpu_cores(value: Any) -> Optional[float]:
    if value is None or value == "?" or value == "unset":
        return None
    if is_number(value):
        return float(value)
    if isinstance(value, str):
        text = value.strip()
        if text.endswith("m"):
            return float(text[:-1]) / 1000.0
        return float(text)
    return None


def parse_mem_bytes(value: Any) -> Optional[float]:
    if value is None or value == "?" or value == "unset":
        return None
    if is_number(value):
        return float(value)
    if isinstance(value, str):
        text = value.strip()
        units = {
            "Ki": 1024.0,
            "Mi": 1024.0**2,
            "Gi": 1024.0**3,
            "Ti": 1024.0**4,
            "K": 1000.0,
            "M": 1000.0**2,
            "G": 1000.0**3,
            "T": 1000.0**4,
        }
        for suffix, mult in units.items():
            if text.endswith(suffix):
                return float(text[: -len(suffix)]) * mult
        if text.endswith("m"):
            return float(text[:-1]) / 1000.0
        return float(text)
    return None


def format_cpu_m(cores: Optional[float]) -> str:
    if cores is None:
        return "unset"
    millis = int(round(cores * 1000.0))
    return f"{millis}m"


def format_cpu_rounded(cores: Optional[float], step_m: int) -> str:
    if cores is None:
        return "unset"
    rounded = ceil_to_step(cores * 1000.0, float(step_m))
    return f"{int(rounded)}m"


def format_mem_mi(nbytes: Optional[float]) -> str:
    if nbytes is None:
        return "unset"
    mi = nbytes / (1024.0**2)
    if abs(mi - round(mi)) < 0.05:
        return f"{int(round(mi))}Mi"
    return f"{mi:.0f}Mi"


def format_mem_rounded(nbytes: Optional[float], step_mi: int) -> str:
    if nbytes is None:
        return "unset"
    mi = nbytes / (1024.0**2)
    rounded = ceil_to_step(mi, float(step_mi))
    return f"{int(rounded)}Mi"


def pct_change(current: float, recommended: float) -> float:
    if current == 0:
        return 0.0
    return (recommended - current) / current * 100.0


def workload_label(obj: dict) -> str:
    ns = obj.get("namespace", "?")
    name = obj.get("name", "?")
    container = obj.get("container", "")
    if container and container != name:
        return f"{ns}/{name}/{container}"
    return f"{ns}/{name}"


def recommendation_info(scan: dict, resource: str) -> Optional[str]:
    info = (scan.get("recommended") or {}).get("info") or {}
    return info.get(resource)


def insufficient_reason(scan: dict) -> Optional[str]:
    for resource in ("cpu", "memory"):
        info = recommendation_info(scan, resource)
        if isinstance(info, str) and info:
            lowered = info.lower()
            if "not enough data" in lowered or "no data" in lowered:
                return info
    warnings = scan.get("object", {}).get("warnings") or []
    if warnings:
        return ",".join(str(w) for w in warnings)
    return None


def build_report_message(data: dict) -> str:
    scans = data.get("scans") or []
    workloads = {(s.get("object", {}).get("namespace"), s.get("object", {}).get("name"), s.get("object", {}).get("kind")) for s in scans}
    containers_total = len(scans)

    under = []
    over = []
    missing = {
        "cpu_request": [],
        "cpu_limit": [],
        "memory_request": [],
        "memory_limit": [],
    }
    insufficient = []
    adjusted = 0
    ok_count = 0
    insufficient_count = 0

    cpu_save = 0.0
    mem_save = 0.0
    cpu_current_total = 0.0
    mem_current_total = 0.0

    for scan in scans:
        obj = scan.get("object") or {}
        label = workload_label(obj)
        alloc = obj.get("allocations") or {}
        rec = scan.get("recommended") or {}
        cur_req = alloc.get("requests") or {}
        cur_lim = alloc.get("limits") or {}
        rec_req = rec.get("requests") or {}
        rec_lim = rec.get("limits") or {}

        cur_cpu_req = parse_cpu_cores(extract_value(cur_req.get("cpu")))
        cur_mem_req = parse_mem_bytes(extract_value(cur_req.get("memory")))
        cur_cpu_lim = parse_cpu_cores(extract_value(cur_lim.get("cpu")))
        cur_mem_lim = parse_mem_bytes(extract_value(cur_lim.get("memory")))

        rec_cpu_req_raw = parse_cpu_cores(extract_value(rec_req.get("cpu")))
        rec_mem_req_raw = parse_mem_bytes(extract_value(rec_req.get("memory")))
        rec_cpu_lim_raw = parse_cpu_cores(extract_value(rec_lim.get("cpu")))
        rec_mem_lim_raw = parse_mem_bytes(extract_value(rec_lim.get("memory")))

        reason = insufficient_reason(scan)
        if reason and rec_cpu_req_raw is None and rec_mem_req_raw is None:
            insufficient_count += 1
            insufficient.append(label)
            continue

        if cur_cpu_req is None:
            missing["cpu_request"].append(label)
        if cur_cpu_lim is None:
            missing["cpu_limit"].append(label)
        if cur_mem_req is None:
            missing["memory_request"].append(label)
        if cur_mem_lim is None:
            missing["memory_limit"].append(label)

        container_adjusted = False

        if cur_cpu_req is not None and rec_cpu_req_raw is not None:
            rec_cpu = ceil_to_step(rec_cpu_req_raw * 1000.0, float(CPU_REQ_STEP_M)) / 1000.0
            cpu_current_total += cur_cpu_req
            cpu_save += cur_cpu_req - rec_cpu
            delta = rec_cpu - cur_cpu_req
            if abs(delta) >= 0.001:
                container_adjusted = True
                entry = {
                    "label": label,
                    "resource": "cpu",
                    "kind": "request",
                    "current": format_cpu_m(cur_cpu_req),
                    "recommended": format_cpu_rounded(rec_cpu_req_raw, CPU_REQ_STEP_M),
                    "pct": pct_change(cur_cpu_req, rec_cpu),
                    "abs_save": abs(delta),
                    "increase": delta > 0,
                }
                (under if delta > 0 else over).append(entry)

        if cur_mem_req is not None and rec_mem_req_raw is not None:
            rec_mem = ceil_to_step(rec_mem_req_raw / (1024.0**2), float(MEM_REQ_STEP_MI)) * (1024.0**2)
            mem_current_total += cur_mem_req
            mem_save += cur_mem_req - rec_mem
            delta = rec_mem - cur_mem_req
            if abs(delta) >= 1024.0**2:
                container_adjusted = True
                entry = {
                    "label": label,
                    "resource": "memory",
                    "kind": "request",
                    "current": format_mem_mi(cur_mem_req),
                    "recommended": format_mem_rounded(rec_mem_req_raw, MEM_REQ_STEP_MI),
                    "pct": pct_change(cur_mem_req, rec_mem),
                    "abs_save": abs(delta),
                    "increase": delta > 0,
                }
                (under if delta > 0 else over).append(entry)

        if cur_cpu_lim is not None and rec_cpu_lim_raw is not None:
            rec_cpu_l = ceil_to_step(rec_cpu_lim_raw * 1000.0, float(CPU_LIM_STEP_M)) / 1000.0
            delta = rec_cpu_l - cur_cpu_lim
            if abs(delta) >= 0.001:
                container_adjusted = True
                entry = {
                    "label": label,
                    "resource": "cpu",
                    "kind": "limit",
                    "current": format_cpu_m(cur_cpu_lim),
                    "recommended": format_cpu_rounded(rec_cpu_lim_raw, CPU_LIM_STEP_M),
                    "pct": pct_change(cur_cpu_lim, rec_cpu_l),
                    "abs_save": abs(delta),
                    "increase": delta > 0,
                }
                (under if delta > 0 else over).append(entry)

        if cur_mem_lim is not None and rec_mem_lim_raw is not None:
            rec_mem_l = ceil_to_step(rec_mem_lim_raw / (1024.0**2), float(MEM_LIM_STEP_MI)) * (1024.0**2)
            delta = rec_mem_l - cur_mem_lim
            if abs(delta) >= 1024.0**2:
                container_adjusted = True
                entry = {
                    "label": label,
                    "resource": "memory",
                    "kind": "limit",
                    "current": format_mem_mi(cur_mem_lim),
                    "recommended": format_mem_rounded(rec_mem_lim_raw, MEM_LIM_STEP_MI),
                    "pct": pct_change(cur_mem_lim, rec_mem_l),
                    "abs_save": abs(delta),
                    "increase": delta > 0,
                }
                (under if delta > 0 else over).append(entry)

        if reason and (rec_cpu_req_raw is None or rec_mem_req_raw is None):
            insufficient_count += 1
            insufficient.append(label)

        if container_adjusted:
            adjusted += 1
        else:
            ok_count += 1

    under.sort(key=lambda e: (-(e["pct"] if e["increase"] else 0), -e["abs_save"]))
    over.sort(key=lambda e: (-e["abs_save"], e["pct"]))

    cpu_save_m = int(round(max(cpu_save, 0.0) * 1000.0))
    mem_save_mi = int(round(max(mem_save, 0.0) / (1024.0**2)))
    cpu_pct = int(round((cpu_save / cpu_current_total) * 100.0)) if cpu_current_total > 0 and cpu_save > 0 else 0
    mem_pct = int(round((mem_save / mem_current_total) * 100.0)) if mem_current_total > 0 and mem_save > 0 else 0

    report_date = datetime.now(ZoneInfo("America/Chicago")).date().isoformat()
    header = [
        f"#Kubernetes Rightsizing Recommendations ({report_date})",
        f"Workloads analyzed: `{len(workloads)}`",
        f"Containers analyzed: `{containers_total}`",
        f"Containers requiring adjustments: `{adjusted}`",
        f"Containers appropriately sized: `{ok_count}`",
        f"Containers with insufficient metrics: `{insufficient_count}`",
        f"Analysis window: `{int(HISTORY_HOURS / 24)}d`",
        "## Potential request savings",
        f"- CPU: `{cpu_save_m}m` (`{cpu_pct}%`)",
        f"- Memory: `{mem_save_mi}Mi` (`{mem_pct}%`)",
    ]

    def change_lines(title: str, items: list) -> list:
        out = [f"## {title}"]
        if not items:
            out.append("- None")
            return out
        shown = 0
        for item in items:
            if shown >= MAX_SECTION_ITEMS:
                out.append(f"- …and {len(items) - shown} more")
                break
            marker = ""
            if item["increase"] and item["pct"] >= SIGNIFICANT_INCREASE_RATIO * 100.0:
                marker = " :warning:"
            out.append(
                f"- `{item['label']}`: {item['resource']} {item['kind']} `{item['current']}` → `{item['recommended']}` (`{item['pct']:+.1f}%`){marker}"
            )
            shown += 1
        return out

    def missing_block() -> list:
        out = [
            "## Missing resource allocations",
            "Counts represent containers with missing allocations.",
            f"- CPU requests `{len(missing['cpu_request'])}/{containers_total}`, limits `{len(missing['cpu_limit'])}/{containers_total}`",
            f"- Memory requests `{len(missing['memory_request'])}/{containers_total}`, limits `{len(missing['memory_limit'])}/{containers_total}`",
        ]
        sections = [
            ("Missing memory limits", missing["memory_limit"]),
            ("Missing memory requests", missing["memory_request"]),
            ("Missing CPU requests", missing["cpu_request"]),
            ("Missing CPU limits", missing["cpu_limit"]),
        ]
        for title, items in sections:
            if not items:
                continue
            unique = sorted(set(items))
            out.append(f"### {title}")
            for label in unique[:MAX_SECTION_ITEMS]:
                out.append(f"- `{label}`")
            if len(unique) > MAX_SECTION_ITEMS:
                out.append(f"- …and {len(unique) - MAX_SECTION_ITEMS} more")
        return out

    def insufficient_block() -> list:
        out = ["## Insufficient metrics"]
        if not insufficient:
            out.append("- None")
            return out
        unique = sorted(set(insufficient))
        for label in unique[:MAX_SECTION_ITEMS]:
            out.append(f"- `{label}`")
        if len(unique) > MAX_SECTION_ITEMS:
            out.append(f"- …and {len(unique) - MAX_SECTION_ITEMS} more")
        return out

    sections = [
        change_lines("Underprovisioned containers", under),
        change_lines("Overprovisioned containers", over),
        missing_block(),
        insufficient_block(),
    ]
    lines = list(header)
    for section in sections:
        candidate = lines + section
        text = "\n".join(candidate)
        if len(text) > DISCORD_CONTENT_LIMIT:
            remaining = DISCORD_CONTENT_LIMIT - len("\n".join(lines)) - 20
            if remaining > 40:
                partial = []
                used = 0
                for row in section:
                    add = len(row) + (1 if partial else 0)
                    if used + add > remaining:
                        break
                    partial.append(row)
                    used += add
                if partial:
                    lines.extend(partial)
            lines.append("…(truncated)")
            break
        lines = candidate
    return "\n".join(lines)


def failure_message(reason: str) -> str:
    safe = reason.replace("http", "hxxp")
    if len(safe) > 500:
        safe = safe[:500] + "…"
    report_date = datetime.now(ZoneInfo("America/Chicago")).date().isoformat()
    return f"# `{report_date}` Kubernetes Rightsizing Recommendations\nStatus: `failed`\nReason: `" + safe + "`"


def prom_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def prom_labels(**labels: str) -> str:
    parts = [f'{key}="{prom_escape(val)}"' for key, val in labels.items() if val]
    return "{" + ",".join(parts) + "}"


def build_prometheus_metrics(data: dict) -> str:
    """Build exposition text for Grafana dashboard 21540 (krr_recommended_*).

    CPU values are cores; memory values are bytes. Label `namespace` becomes
    `exported_namespace` when Prometheus scrapes Pushgateway via kube SD.
    """
    lines = [
        "# TYPE krr_recommended_requests_cpu gauge",
        "# TYPE krr_recommended_requests_memory gauge",
        "# TYPE krr_recommended_limits_cpu gauge",
        "# TYPE krr_recommended_limits_memory gauge",
    ]
    samples = 0
    for scan in data.get("scans") or []:
        obj = scan.get("object") or {}
        rec = scan.get("recommended") or {}
        rec_req = rec.get("requests") or {}
        rec_lim = rec.get("limits") or {}
        labels = prom_labels(
            kind=str(obj.get("kind") or ""),
            name=str(obj.get("name") or ""),
            namespace=str(obj.get("namespace") or ""),
            container=str(obj.get("container") or ""),
        )
        metrics = (
            ("krr_recommended_requests_cpu", parse_cpu_cores(extract_value(rec_req.get("cpu")))),
            ("krr_recommended_requests_memory", parse_mem_bytes(extract_value(rec_req.get("memory")))),
            ("krr_recommended_limits_cpu", parse_cpu_cores(extract_value(rec_lim.get("cpu")))),
            ("krr_recommended_limits_memory", parse_mem_bytes(extract_value(rec_lim.get("memory")))),
        )
        for metric_name, value in metrics:
            if value is None:
                continue
            lines.append(f"{metric_name}{labels} {value}")
            samples += 1
    lines.append(f"# samples {samples}")
    lines.append("")
    return "\n".join(lines)


def push_metrics(pushgateway_url: str, data: dict) -> None:
    body = build_prometheus_metrics(data).encode("utf-8")
    base = pushgateway_url.rstrip("/")
    url = f"{base}/metrics/job/{PUSHGATEWAY_JOB}"
    last_error: Optional[Exception] = None
    for attempt in range(HTTP_ATTEMPTS):
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "text/plain; version=0.0.4; charset=utf-8", "User-Agent": "homelab-krr"},
            method="PUT",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                if 200 <= resp.status < 300:
                    print(f"pushed krr metrics to {url} ({len(body)} bytes)", flush=True)
                    return
                raise RuntimeError(f"pushgateway status {resp.status}")
        except urllib.error.HTTPError as exc:
            last_error = exc
            retryable = exc.code == 429 or 500 <= exc.code < 600
            if not retryable or attempt == HTTP_ATTEMPTS - 1:
                raise RuntimeError(f"pushgateway http {exc.code}") from exc
            time.sleep(HTTP_BASE_DELAY_S * (2**attempt))
        except Exception as exc:
            last_error = exc
            if attempt == HTTP_ATTEMPTS - 1:
                raise
            time.sleep(HTTP_BASE_DELAY_S * (2**attempt))
    if last_error:
        raise last_error


def post_discord(webhook_url: str, content: str) -> None:
    payload = json.dumps(
        {
            "content": content,
            "allowed_mentions": {"parse": []},
        }
    ).encode("utf-8")
    ctx = ssl.create_default_context()
    last_error: Optional[Exception] = None
    for attempt in range(HTTP_ATTEMPTS):
        req = urllib.request.Request(
            webhook_url,
            data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "homelab-krr"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
                if 200 <= resp.status < 300:
                    return
                raise RuntimeError(f"discord status {resp.status}")
        except urllib.error.HTTPError as exc:
            last_error = exc
            retryable = exc.code == 429 or 500 <= exc.code < 600
            if not retryable or attempt == HTTP_ATTEMPTS - 1:
                raise RuntimeError(f"discord http {exc.code}") from exc
            delay = HTTP_BASE_DELAY_S * (2**attempt)
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            if retry_after:
                try:
                    delay = max(delay, float(retry_after))
                except ValueError:
                    pass
            time.sleep(delay)
        except Exception as exc:
            last_error = exc
            if attempt == HTTP_ATTEMPTS - 1:
                raise
            time.sleep(HTTP_BASE_DELAY_S * (2**attempt))
    if last_error:
        raise last_error


def run_krr() -> int:
    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    completed = subprocess.run(KRR_ARGS, check=False)
    return int(completed.returncode)


def main() -> int:
    webhook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook:
        print("DISCORD_WEBHOOK_URL is required", file=sys.stderr)
        return 1
    pushgateway = os.environ.get("PUSHGATEWAY_URL", DEFAULT_PUSHGATEWAY_URL).strip()

    krr_rc = run_krr()
    content: str
    fatal = False
    report_data: Optional[dict] = None

    if krr_rc != 0:
        fatal = True
        content = failure_message(f"krr exited with code {krr_rc}")
    elif not os.path.exists(REPORT_PATH):
        fatal = True
        content = failure_message("krr report file missing")
    else:
        try:
            raw = open(REPORT_PATH, "r", encoding="utf-8").read()
            print(raw, flush=True)
            data = json.loads(raw)
            if not isinstance(data, dict) or "scans" not in data:
                raise ValueError("unexpected krr json schema")
            report_data = data
            content = build_report_message(data)
        except Exception as exc:
            fatal = True
            content = failure_message(f"report parse failed: {exc}")

    if report_data is not None and pushgateway:
        try:
            push_metrics(pushgateway, report_data)
        except Exception as exc:
            print(f"metrics push failed: {exc}", file=sys.stderr)
            fatal = True

    try:
        post_discord(webhook, content)
    except Exception as exc:
        print(f"discord delivery failed: {exc}", file=sys.stderr)
        return 1

    return 1 if fatal else 0


if __name__ == "__main__":
    sys.exit(main())
