# Grafana Dashboard & Alerting

Grafana 12.4.1 — Visualization + Unified Alerting

## Contents

- `dashboards/` — Exported dashboard JSON (current production)
- `alerting/` — Alert rules, contact points, mute timings, notification policies
- `templates/` — Custom email template with MUT logo

## Dashboard

Production มี dashboard เดียวที่ใช้งานจริง:

**`miix-network-monitor-bidir.json`** — MIIX Network Monitor — Production + Bidirectional (UID: `miix-production-bidir`)

### Structure (38 panels)

| Layer | Section |
|-------|---------|
| **Intro Row 1** | Building MIIX — Network Traffic Overview (Stacked Bandwidth per VLAN + Inbound vs Outbound) |
| **Intro Row 2** | Live Summary (4 Stat Cards: Total Traffic / Total Flows / Active Endpoints / Unique Sites) |
| **Section 1** | Top 10 Conversations |
| **Section 2** | Top 10 Talkers (+ IP-to-Room mapping) |
| **Section 3** | Top 10 Destinations |
| **Section 4** | Protocol Distribution (TCP/UDP/ICMP) |
| **Section 5** | Application Detection (ASN-based) |
| **Section 6** | Per-Room Usage (VLAN 1311-1341 dropdown filter) |

### Template Variables

- `$resolution` — Last 24 hours / Last 7 days / Last 180 days (maps to `raw_24h` / `agg_5m_7d` / `agg_1h_180d` measurements)
- `$vlan` — 14 VLAN ของอาคาร MIIX สำหรับ Section 6 dropdown

## Alert Rules (4 rules)

| # | Rule | Query | Threshold | For | Severity |
|---|------|-------|-----------|-----|----------|
| 1 | `MIIX-NetFlow-Collector-Health` | `count(in_bytes) FROM raw_24h.netflow WHERE time > now() - 10m` | < 1 | 10m | critical |
| 2 | `MIIX-After-Hours-Activity` | `sum(in_bytes) FROM raw_24h.netflow WHERE time > now() - 30m AND src =~ /^203\.188\.5[2-4]\./` | > 25 MB (26,214,400 bytes) | 30m | warning |
| 3 | `MIIX-Inbound-Anomaly-Detection` | `count(in_bytes) FROM raw_24h.netflow WHERE time > now() - 5m AND "direction" = 'in' GROUP BY "src"` | > 1,000 flows | 5m | critical |
| 4 | `MIIX-Outbound-Anomaly-Detection` | `sum(in_bytes) FROM raw_24h.netflow WHERE time > now() - 5m AND "direction" = 'out' GROUP BY "src"` | > 100 MB (104,857,600 bytes) | 5m | critical |

Reducer: `last` สำหรับ Alert 1-2 (query เดี่ยว), `max` สำหรับ Alert 3-4 (GROUP BY src เพื่อจับ src ใด ๆ ที่เกิน threshold)

## Contact Points (2)

- `Email-MIIX` — Gmail SMTP (port 587) → `${ALERT_EMAIL}`
- `Telegram-MIIX` — Bot → `${TELEGRAM_BOT_TOKEN}` / `${TELEGRAM_CHAT_ID}`

## Mute Timings (1)

- `daytime-mute` — 06:00-20:00 Asia/Bangkok ทุกวัน (ใช้กับ Alert After-Hours-Activity เพื่อให้ fire เฉพาะช่วง 20:00-06:00)

## Notification Policies (8 child routes)

แต่ละ alert_type มี 2 routes (Email + Telegram):

| Match | Receiver | Mute | continue | group_by |
|---|---|---|---|---|
| `alert_type=infrastructure` | Email-MIIX | — | true | — |
| `alert_type=infrastructure` | Telegram-MIIX | — | false | — |
| `alert_type=after-hours` | Email-MIIX | daytime-mute | true | — |
| `alert_type=after-hours` | Telegram-MIIX | daytime-mute | false | — |
| `alert_type=inbound-anomaly` | Email-MIIX | — | true | alertname, src |
| `alert_type=inbound-anomaly` | Telegram-MIIX | — | false | alertname, src |
| `alert_type=outbound-anomaly` | Email-MIIX | — | true | alertname, src |
| `alert_type=outbound-anomaly` | Telegram-MIIX | — | false | alertname, src |

Default receiver: `Telegram-MIIX`

## Notification Templates (4)

- `miix-email-subject` — Email subject line
- `miix-email-body` — Email body (plain text with ASCII separators)
- `miix-telegram` — Telegram message (HTML parse_mode=None to avoid `<` `>` issues)
- `miix-room` — Helper template ใช้ Go template `match` function (regex) แปลง MIIX IP → VLAN + ชื่อห้อง

## Custom Email Template

`templates/ng_alert_notification.html` — แก้ Grafana logo เป็น MUT logo

Mount via docker-compose.yml:
```yaml
volumes:
  - ./grafana_templates/ng_alert_notification.html:/usr/share/grafana/public/emails/ng_alert_notification.html:ro
```

> ⚠️ **Anonymization note:** Dashboard และ alert rule queries ใน repo ใช้ placeholder subnets `192.168.52/53/54.x` หลัง import ต้องแก้ InfluxQL queries (search/replace `192\.168\.5[2-4]\.` → จริงตาม subnet ของระบบ) สำหรับ panel และ alert ให้ match traffic จริง

## Import / Restore

```bash
# Dashboard
curl -X POST -H "Content-Type: application/json" -u admin:admin \
  -d @dashboards/miix-network-monitor-bidir.json \
  http://localhost:3000/api/dashboards/db

# Alert rules + contact points + mute timings + policies + templates
# Use Grafana provisioning files หรือ API:
# https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/
```

## Verification

```bash
# Dashboard available
curl -s -u admin:admin http://localhost:3000/api/search?type=dash-db | jq '.[] | .title'

# Alert rules deployed
curl -s -u admin:admin http://localhost:3000/api/v1/provisioning/alert-rules | jq '. | length'

# Contact points
curl -s -u admin:admin http://localhost:3000/api/v1/provisioning/contact-points | jq '.[] | .name'
```
