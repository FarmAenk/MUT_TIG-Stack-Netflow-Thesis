#!/usr/bin/env python3
"""
Auto-discover unclassified IPs and add them to app classification.
Reads from raw_24h (24h window) for fresh data.
"""

import gzip
import ipaddress
import os
import subprocess
import sys
import logging
from datetime import datetime
from collections import defaultdict
import urllib.request

# ─── Config ───────────────────────────────────────────────────────────────────
TOP_N = 100
MIN_BYTES = 100 * 1024  # 10 MB (lowered for daily checks)

GENERATE_SCRIPT = "/opt/topn_rollup/generate_app_classify.py"
PROD_STAR_FILE = "/root/TIG_PRODUCTION/app_classify.star"
SOURCE_STAR_FILE = "/opt/topn_rollup/app_classify.star"
IP2ASN_URL = "https://iptoasn.com/data/ip2asn-v4.tsv.gz"
TEMP_FILE = "/tmp/ip2asn-v4.tsv.gz"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("/var/log/auto_classify.log"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)


# ─── Step 1: Get Top N "Other" IPs from raw_24h ─────────────────────────────
def get_top_other_ips():
    """Query InfluxDB for top destination IPs tagged as 'Other'"""
    log.info(f"Querying Top {TOP_N} 'Other' destinations from raw_24h (24h window)...")
    
    query = (
        'SELECT sum("in_bytes") FROM "raw_24h"."netflow" '
        'WHERE time > now() - 24h AND "app" = \'Other\' '
        'GROUP BY "dst"'
    )
    
    cmd = [
        "docker", "exec", "influxdb", "influx",
        "-database", "netflow_db",
        "-execute", query,
        "-format", "csv"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        log.error(f"Query failed: {result.stderr}")
        return []
    
    # Parse CSV output
    ip_traffic = []
    for line in result.stdout.strip().split("\n"):
        if not line or "name,tags,time" in line:
            continue
        parts = line.split(",")
        if len(parts) < 4:
            continue
        try:
            dst = parts[1] if "dst=" not in parts[1] else parts[1].split("dst=")[1]
            bytes_val = int(parts[-1])
            if bytes_val < MIN_BYTES:
                continue
            if dst.startswith("192.168.") or dst.startswith("10.") or dst.startswith("172."):
                continue
            ip_traffic.append((dst, bytes_val))
        except Exception:
            continue
    
    ip_traffic.sort(key=lambda x: x[1], reverse=True)
    top_ips = ip_traffic[:TOP_N]
    
    log.info(f"Found {len(top_ips)} 'Other' IPs to classify")
    return top_ips


# ─── Step 2: Download ip2asn database ───────────────────────────────────────
def download_ip2asn():
    log.info(f"Downloading {IP2ASN_URL}...")
    opener = urllib.request.build_opener()
    opener.addheaders = [("User-Agent", "Mozilla/5.0")]
    urllib.request.install_opener(opener)
    urllib.request.urlretrieve(IP2ASN_URL, TEMP_FILE)


# ─── Step 3: Lookup ASN for IPs ─────────────────────────────────────────────
def lookup_asns(ips):
    """Returns dict: {ip: (asn, org_name)}"""
    log.info("Looking up ASNs...")
    ip_ints = {ip: int(ipaddress.ip_address(ip)) for ip, _ in ips}
    results = {}
    
    with gzip.open(TEMP_FILE, "rt", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 5:
                continue
            try:
                start = int(ipaddress.ip_address(parts[0]))
                end = int(ipaddress.ip_address(parts[1]))
                asn = int(parts[2])
                country = parts[3]
                org = parts[4]
            except Exception:
                continue
            
            for ip, ip_int in ip_ints.items():
                if start <= ip_int <= end:
                    results[ip] = (asn, org)
    
    log.info(f"Resolved {len(results)} IPs to ASNs")
    return results


# ─── Step 4: Group by ASN ───────────────────────────────────────────────────
def group_by_asn(ips_with_traffic, ip_asns):
    """Group IPs by ASN, summing traffic"""
    asn_data = defaultdict(lambda: {"bytes": 0, "org": "", "ips": []})
    
    for ip, bytes_val in ips_with_traffic:
        if ip not in ip_asns:
            continue
        asn, org = ip_asns[ip]
        asn_data[asn]["bytes"] += bytes_val
        asn_data[asn]["org"] = org
        asn_data[asn]["ips"].append(ip)
    
    sorted_asns = sorted(asn_data.items(), key=lambda x: x[1]["bytes"], reverse=True)
    return sorted_asns


# ─── Step 5: Update APP_ASNS dict in generate script ────────────────────────
def update_app_asns(new_asns):
    """Add new ASN mappings to generate_app_classify.py"""
    log.info("Updating APP_ASNS dictionary...")
    
    with open(GENERATE_SCRIPT, "r") as f:
        content = f.read()
    
    # Get existing ASNs to avoid duplicates
    existing_asns = set()
    for line in content.split("\n"):
        if "[" in line and "]" in line and ":" in line:
            try:
                bracket_content = line.split("[")[1].split("]")[0]
                for num in bracket_content.split(","):
                    num = num.strip()
                    if num.isdigit():
                        existing_asns.add(int(num))
            except Exception:
                continue
    
    new_entries = []
    for asn, data in new_asns:
        if asn in existing_asns:
            continue
        app_name = data["org"].split()[0] if data["org"] else f"ASN-{asn}"
        app_name = "".join(c if c.isalnum() or c in "-/" else "_" for c in app_name)
        if len(app_name) > 20:
            app_name = app_name[:20]
        
        bytes_mb = data["bytes"] / (1024 * 1024)
        new_entries.append((app_name, asn, data["org"], bytes_mb))
        log.info(f"  + {app_name} (ASN {asn}, {bytes_mb:.1f} MB, {data['org']})")
    
    if not new_entries:
        log.info("No new ASNs to add")
        return False
    
    insert_lines = []
    for app_name, asn, org, mb in new_entries:
        insert_lines.append(f'    "{app_name}":   [{asn}],  # Auto-added: {org} ({mb:.0f} MB)')
    
    insert_text = "\n".join(insert_lines)
    
    marker = '    "Thai-Local":'
    if marker not in content:
        log.error("Cannot find insertion point in script")
        return False
    
    idx = content.find(marker)
    end_idx = content.find("}", idx)
    
    new_content = (
        content[:end_idx] + 
        insert_text + "\n" +
        content[end_idx:]
    )
    
    with open(GENERATE_SCRIPT, "w") as f:
        f.write(new_content)
    
    log.info(f"Added {len(new_entries)} new app classifications")
    return True


# ─── Step 6: Regenerate and restart ─────────────────────────────────────────
def regenerate_and_restart():
    log.info("Regenerating app_classify.star...")
    result = subprocess.run(
        ["python3", GENERATE_SCRIPT],
        capture_output=True, text=True,
        cwd=os.path.dirname(GENERATE_SCRIPT)
    )
    if result.returncode != 0:
        log.error(f"Generation failed: {result.stderr}")
        return False
    log.info(result.stdout)
    
    log.info("Copying to production...")
    subprocess.run(["cp", SOURCE_STAR_FILE, PROD_STAR_FILE])
    
    log.info("Restarting Telegraf...")
    subprocess.run(
        ["docker", "compose", "restart", "telegraf"],
        cwd="/root/TIG_PRODUCTION"
    )
    log.info("Done")
    return True


# ─── Main ───────────────────────────────────────────────────────────────────
def main():
    log.info("=== Auto-classify START ===")
    
    top_ips = get_top_other_ips()
    if not top_ips:
        log.info("No 'Other' IPs found above threshold. Exiting.")
        return
    
    download_ip2asn()
    ip_asns = lookup_asns(top_ips)
    new_asns = group_by_asn(top_ips, ip_asns)
    
    if update_app_asns(new_asns):
        regenerate_and_restart()
    
    if os.path.exists(TEMP_FILE):
        os.remove(TEMP_FILE)
    
    log.info("=== Auto-classify DONE ===")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log.error(f"FATAL ERROR: {e}", exc_info=True)
        sys.exit(1)
