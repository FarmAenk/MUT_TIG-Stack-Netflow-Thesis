#!/usr/bin/env python3
"""TopN Rollup v7 — bidirectional split by direction tag."""
import sys, logging, requests
from datetime import datetime, timezone

INFLUX_URL = "http://localhost:8086"
DATABASE = "netflow_db"
TOP_N = 200
WINDOW = "5m"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('/var/log/topn_rollup.log'),
        logging.StreamHandler()
    ]
)
log = logging.getLogger()

NL = chr(10)  # newline char without escape headaches


def query(q):
    r = requests.get(f"{INFLUX_URL}/query", params={"db": DATABASE, "q": q}, timeout=60)
    r.raise_for_status()
    return r.json()


def write_points(rp, lines):
    if not lines:
        return
    r = requests.post(
        f"{INFLUX_URL}/write",
        params={"db": DATABASE, "rp": rp, "precision": "s"},
        data=NL.join(lines),
        timeout=60,
    )
    r.raise_for_status()


def escape_tag(v):
    s = str(v)
    s = s.replace(",", r"\,")
    s = s.replace("=", r"\=")
    s = s.replace(" ", r"\ ")
    return s


def rollup_destinations(ts):
    q = (
        'SELECT sum("in_bytes") AS "v", sum("in_packets") AS "p" '
        'FROM "raw_24h"."netflow" '
        'WHERE time >= now() - 5m AND time < now() '
        'AND "src" =~ /^192\.168\.5/ '
        'AND "dst" !~ /^192\.168\./ '
        'AND "dst" !~ /^224\./ AND "dst" !~ /^10\./ '
        'AND "dst" !~ /^172\./ AND "dst" !~ /^192\.168\./ '
        'GROUP BY "dst", "app", "direction"'
    )
    result = query(q)
    series = result.get('results', [{}])[0].get('series', [])

    by_dir = {}
    for s in series:
        tags = s.get('tags', {})
        dst = tags.get('dst', '')
        app = tags.get('app', 'Other')
        direction = tags.get('direction', '')
        if not dst:
            continue
        vals = s.get('values', [])
        if not vals:
            continue
        b = sum(v[1] for v in vals if v[1] is not None)
        p = sum(v[2] for v in vals if v[2] is not None)
        if b > 0:
            by_dir.setdefault(direction, []).append((dst, app, b, p))

    lines = []
    summary = []
    for direction, recs in by_dir.items():
        recs.sort(key=lambda x: x[2], reverse=True)
        top = recs[:TOP_N]
        for dst, app, b, p in top:
            dir_tag = f",direction={escape_tag(direction)}" if direction else ""
            lines.append(
                f"topn_destinations,dst={escape_tag(dst)},app={escape_tag(app)}{dir_tag} "
                f"in_bytes={int(b)}i,in_packets={int(p)}i {ts}"
            )
        summary.append(f"{direction or 'no-dir'}:{len(recs)}>{len(top)}")
    write_points("topn_180d", lines)
    log.info(f"Destinations [{', '.join(summary)}] wrote {len(lines)} lines")


def rollup_conversations(ts):
    q = (
        'SELECT sum("in_bytes") AS "v", sum("in_packets") AS "p" '
        'FROM "raw_24h"."netflow" '
        'WHERE time >= now() - 5m AND time < now() '
        'AND "src" =~ /^192\.168\.5/ '
        'AND "dst" !~ /^192\.168\./ '
        'AND "dst" !~ /^224\./ AND "dst" !~ /^10\./ '
        'AND "dst" !~ /^172\./ AND "dst" !~ /^192\.168\./ '
        'GROUP BY "src", "dst", "app", "direction"'
    )
    result = query(q)
    series = result.get('results', [{}])[0].get('series', [])

    by_dir = {}
    for s in series:
        tags = s.get('tags', {})
        src = tags.get('src', '')
        dst = tags.get('dst', '')
        app = tags.get('app', 'Other')
        direction = tags.get('direction', '')
        if not src or not dst:
            continue
        vals = s.get('values', [])
        if not vals:
            continue
        b = sum(v[1] for v in vals if v[1] is not None)
        p = sum(v[2] for v in vals if v[2] is not None)
        if b > 0:
            by_dir.setdefault(direction, []).append((src, dst, app, b, p))

    lines = []
    summary = []
    for direction, recs in by_dir.items():
        recs.sort(key=lambda x: x[3], reverse=True)
        top = recs[:TOP_N]
        for src, dst, app, b, p in top:
            dir_tag = f",direction={escape_tag(direction)}" if direction else ""
            lines.append(
                f"topn_conversations,src={escape_tag(src)},dst={escape_tag(dst)},app={escape_tag(app)}{dir_tag} "
                f"in_bytes={int(b)}i,in_packets={int(p)}i {ts}"
            )
        summary.append(f"{direction or 'no-dir'}:{len(recs)}>{len(top)}")
    write_points("topn_180d", lines)
    log.info(f"Conversations [{', '.join(summary)}] wrote {len(lines)} lines")


def main():
    log.info("=== TopN Rollup START (bidirectional v7) ===")
    now = datetime.now(timezone.utc)
    minute = (now.minute // 5) * 5
    ts = int(now.replace(minute=minute, second=0, microsecond=0).timestamp())

    try:
        rollup_destinations(ts)
    except Exception as e:
        log.error(f"Destinations rollup failed: {e}")

    try:
        rollup_conversations(ts)
    except Exception as e:
        log.error(f"Conversations rollup failed: {e}")

    log.info("=== TopN Rollup DONE ===")


if __name__ == "__main__":
    main()
