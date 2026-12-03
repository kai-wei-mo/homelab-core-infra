#!/usr/bin/env python3
"""One-shot USD→CAD check against the Wise rates API."""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

DEFAULT_WISE_API = "https://api.wise-sandbox.com/v1/rates"
DEFAULT_RATE_THRESHOLD = 1.42
DEFAULT_HISTORY_DAYS = 30
DEFAULT_HISTORY_GROUP = "day"
SPARK_BLOCKS = "▁▂▃▄▅▆▇█"
SPARK_WIDTH = 48
AVATAR_URL = "https://i.pinimg.com/736x/b8/b3/79/b8b3798af6e3eb9ebd0f7be06edfbbef.jpg"


class WiseError(Exception):
    pass


def wise_get(params: dict[str, str]) -> object:
    token = os.environ.get("WISE_TOKEN")
    if not token:
        raise WiseError("WISE_TOKEN not set")

    base = os.environ.get("WISE_API", DEFAULT_WISE_API)
    url = f"{base}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode(errors="replace")[:500]
        raise WiseError(f"Wise API {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise WiseError(f"Wise API request failed: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise WiseError(f"Wise API returned invalid JSON: {exc}") from exc


def parse_rate(payload: object) -> float:
    rate_obj = payload[0] if isinstance(payload, list) else payload
    if not isinstance(rate_obj, dict) or "rate" not in rate_obj:
        raise WiseError(f"Unexpected Wise rate payload: {payload!r}")
    return float(rate_obj["rate"])


def fetch_rate() -> float:
    return parse_rate(wise_get({"source": "USD", "target": "CAD"}))


def fetch_history(days: int, group: str, tz: ZoneInfo) -> list[float]:
    end = datetime.now(tz)
    start = end - timedelta(days=days)
    payload = wise_get(
        {
            "source": "USD",
            "target": "CAD",
            "from": start.strftime("%Y-%m-%d"),
            "to": end.strftime("%Y-%m-%d"),
            "group": group,
        }
    )
    if not isinstance(payload, list):
        raise WiseError(f"Unexpected Wise history payload: {payload!r}")

    points: list[tuple[str, float]] = []
    for item in payload:
        if not isinstance(item, dict) or "time" not in item or "rate" not in item:
            raise WiseError(f"Unexpected Wise history point: {item!r}")
        points.append((str(item["time"]), float(item["rate"])))
    points.sort(key=lambda point: point[0])
    return [rate for _, rate in points]


def sparkline(rates: list[float], width: int = SPARK_WIDTH) -> str:
    if len(rates) < 2:
        return ""
    if len(rates) > width:
        step = len(rates) / width
        rates = [rates[int(i * step)] for i in range(width)]
    low, high = min(rates), max(rates)
    span = high - low
    if span == 0:
        return SPARK_BLOCKS[0] * len(rates)
    last = len(SPARK_BLOCKS) - 1
    return "".join(
        SPARK_BLOCKS[round((rate - low) / span * last)] for rate in rates
    )


def notify_discord(content: str) -> None:
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        raise SystemExit("DISCORD_WEBHOOK_URL not set")

    ping_user_id = os.environ.get("DISCORD_PING_USER_ID", "").strip()
    prefix = f"<@{ping_user_id}> " if ping_user_id else ""
    payload = json.dumps(
        {
            "username": "fx-watchdog",
            "content": f"{prefix}{content}",
            "avatar_url": AVATAR_URL,
        }
    ).encode()
    request = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            response.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode(errors="replace")[:500]
        raise SystemExit(f"Discord webhook {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"Discord webhook failed: {exc.reason}") from exc


def main() -> None:
    threshold = float(os.environ.get("RATE_THRESHOLD", str(DEFAULT_RATE_THRESHOLD)))
    history_days = int(os.environ.get("HISTORY_DAYS", str(DEFAULT_HISTORY_DAYS)))
    history_group = os.environ.get("HISTORY_GROUP", DEFAULT_HISTORY_GROUP)
    tz = ZoneInfo(os.environ.get("MARKET_TZ", "America/Toronto"))

    try:
        rate = fetch_rate()
    except WiseError as exc:
        raise SystemExit(str(exc)) from exc

    print(f"USD→CAD rate: {rate:.4f} threshold: {threshold:.2f}", flush=True)
    if rate <= threshold:
        return

    history_note = ""
    try:
        history = fetch_history(history_days, history_group, tz)
    except WiseError as exc:
        print(f"history skipped: {exc}", flush=True)
        history = []
    if len(history) >= 2:
        low, high = min(history), max(history)
        history_note = (
            f"\nlast {history_days} days `{low:.4f}`–`{high:.4f}` {sparkline(history)}"
        )

    notify_discord(
        f"USD→CAD rate is at `{rate:.4f}`, threshold `{threshold:.2f}`{history_note}"
    )


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
