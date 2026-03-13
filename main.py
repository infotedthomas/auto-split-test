#!/usr/bin/env python3
"""
AutoColdMail — Autonomous cold email copy optimizer.

Mirrors the autoresearch pattern:
1. Check current experiment stats (reply rate)
2. If enough data, evaluate and log results
3. Generate new copy variant via Claude
4. Launch new campaign on Instantly
5. Repeat every hour via GitHub Actions

Usage:
    python main.py                  # Run one optimization cycle
    python main.py --init leads.csv # Initialize with a lead CSV file
    python main.py --status         # Print current experiment status
"""

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone

import config
from instantly_client import InstantlyClient
from copy_generator import generate_email_copy


def log(msg):
    print(f"[{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}] {msg}")


# ---- Results TSV ----

def load_results():
    """Load results.tsv into a list of dicts."""
    if not os.path.exists(config.RESULTS_FILE):
        return []
    results = []
    with open(config.RESULTS_FILE, "r") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            results.append(row)
    return results


def append_result(row):
    """Append a result row to results.tsv."""
    file_exists = os.path.exists(config.RESULTS_FILE)
    fieldnames = ["experiment", "campaign_id", "subject", "body", "sent", "opened",
                  "replies", "reply_rate", "open_rate", "status", "description", "timestamp"]
    with open(config.RESULTS_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t")
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def get_next_experiment_number(results):
    if not results:
        return 1
    return max(int(r.get("experiment", 0)) for r in results) + 1


# ---- Lead Pool ----

def load_lead_pool(csv_path):
    """Load leads from a CSV file. Expected columns: email, firstName (optional others)."""
    leads = []
    with open(csv_path, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            lead = {"email": row["email"]}
            if "firstName" in row and row["firstName"]:
                lead["first_name"] = row["firstName"]
            if "first_name" in row and row["first_name"]:
                lead["first_name"] = row["first_name"]
            if "lastName" in row and row["lastName"]:
                lead["last_name"] = row["lastName"]
            if "last_name" in row and row["last_name"]:
                lead["last_name"] = row["last_name"]
            if "companyName" in row or "company_name" in row:
                lead["company_name"] = row.get("companyName", row.get("company_name", ""))
            leads.append(lead)
    return leads


def get_used_lead_emails(results, client):
    """Get set of emails already assigned to previous experiments."""
    used = set()
    for r in results:
        cid = r.get("campaign_id")
        if not cid:
            continue
        try:
            resp = client.list_leads(campaign_id=cid, limit=1000)
            lead_list = resp if isinstance(resp, list) else resp.get("items", resp.get("data", []))
            for lead in lead_list:
                email = lead.get("email", "")
                if email:
                    used.add(email.lower())
        except Exception:
            pass
    return used


def get_fresh_leads(all_leads, used_emails, batch_size):
    """Return a batch of leads not yet used in any experiment."""
    fresh = [l for l in all_leads if l["email"].lower() not in used_emails]
    return fresh[:batch_size]


# ---- State File (tracks current experiment) ----

STATE_FILE = "state.json"


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


# ---- Campaign Helpers ----

def get_our_campaigns(client):
    """Get all campaigns created by this system."""
    all_camps = client.list_campaigns()
    return [c for c in all_camps if c.get("name", "").startswith(f"[{config.CAMPAIGN_PREFIX}")]


def parse_analytics(analytics_data):
    """Extract sent, opened, replied counts from analytics response."""
    # The analytics response format varies — handle multiple shapes
    if isinstance(analytics_data, dict):
        # Could be nested under 'data' or directly available
        data = analytics_data.get("data", analytics_data)
        if isinstance(data, list) and data:
            data = data[0]
        sent = int(data.get("sent", data.get("emails_sent", data.get("total_sent", 0))))
        opened = int(data.get("opened", data.get("emails_opened", data.get("total_opened", 0))))
        replied = int(data.get("replied", data.get("emails_replied", data.get("total_replied", 0))))
        return sent, opened, replied
    return 0, 0, 0


# ---- Core Loop ----

def run_init(csv_path):
    """Initialize: upload all leads from CSV to a lead list for future use."""
    if not os.path.exists(csv_path):
        log(f"ERROR: File not found: {csv_path}")
        sys.exit(1)

    leads = load_lead_pool(csv_path)
    log(f"Loaded {len(leads)} leads from {csv_path}")

    # Save leads locally for the system to draw from
    os.makedirs("leads", exist_ok=True)
    dest = os.path.join("leads", "pool.csv")
    fieldnames = ["email", "first_name", "last_name", "company_name"]
    with open(dest, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for lead in leads:
            writer.writerow({k: lead.get(k, "") for k in fieldnames})

    log(f"Lead pool saved to {dest} ({len(leads)} leads)")
    log("Run 'python main.py' to start the first experiment.")


def run_status():
    """Print current status."""
    results = load_results()
    state = load_state()

    log(f"Total experiments: {len(results)}")
    if state:
        log(f"Current experiment: #{state.get('experiment', '?')} "
            f"(campaign: {state.get('campaign_id', '?')})")
        log(f"Started: {state.get('started_at', '?')}")

    if results:
        log("\n--- Results ---")
        log(f"{'#':<4} {'Reply%':<8} {'Sent':<6} {'Replies':<8} {'Status':<8} Description")
        for r in results:
            log(f"{r['experiment']:<4} {r['reply_rate']:<8} {r['sent']:<6} "
                f"{r['replies']:<8} {r['status']:<8} {r['description']}")

        # Best performer
        evaluated = [r for r in results if r["status"] in ("keep", "discard")]
        if evaluated:
            best = max(evaluated, key=lambda r: float(r["reply_rate"]))
            log(f"\nBest so far: Experiment #{best['experiment']} "
                f"with {best['reply_rate']}% reply rate")


def run_cycle():
    """Run one optimization cycle."""
    client = InstantlyClient()
    results = load_results()
    state = load_state()

    # Step 0: Verify we have leads and a sending account
    pool_path = os.path.join("leads", "pool.csv")
    if not os.path.exists(pool_path):
        log("ERROR: No lead pool found. Run: python main.py --init <leads.csv>")
        sys.exit(1)

    accounts = client.list_accounts()
    account_list = accounts if isinstance(accounts, list) else accounts.get("items", accounts.get("data", []))
    if not account_list:
        log("ERROR: No email accounts found in Instantly.")
        sys.exit(1)
    sending_email = account_list[0]["email"]
    log(f"Sending account: {sending_email}")

    all_leads = load_lead_pool(pool_path)
    log(f"Lead pool: {len(all_leads)} total")

    # Step 1: Check current experiment
    current_campaign_id = state.get("campaign_id")
    current_experiment = state.get("experiment")

    if current_campaign_id:
        log(f"Checking experiment #{current_experiment} (campaign: {current_campaign_id})...")

        try:
            analytics = client.get_campaign_analytics(current_campaign_id)
            sent, opened, replied = parse_analytics(analytics)
        except Exception as e:
            log(f"Warning: Could not fetch analytics: {e}")
            sent, opened, replied = 0, 0, 0

        reply_rate = round((replied / sent * 100), 2) if sent > 0 else 0.0
        open_rate = round((opened / sent * 100), 2) if sent > 0 else 0.0

        log(f"  Sent: {sent}, Opened: {opened}, Replies: {replied}, "
            f"Reply rate: {reply_rate}%, Open rate: {open_rate}%")

        # Check if we have enough data to evaluate
        started_at = state.get("started_at", "")
        hours_running = 0
        if started_at:
            start_dt = datetime.fromisoformat(started_at)
            hours_running = (datetime.now(timezone.utc) - start_dt).total_seconds() / 3600

        if hours_running < config.MIN_HOURS_BEFORE_EVAL:
            log(f"  Only {hours_running:.1f}h elapsed (need {config.MIN_HOURS_BEFORE_EVAL}h). "
                f"Waiting for more data.")
            return

        if sent < config.MIN_EMAILS_SENT_BEFORE_EVAL:
            log(f"  Only {sent} sent (need {config.MIN_EMAILS_SENT_BEFORE_EVAL}). "
                f"Waiting for more sends.")
            return

        # Evaluate: compare to best previous result
        evaluated = [r for r in results if r["status"] in ("keep", "discard")]
        best_rate = max((float(r["reply_rate"]) for r in evaluated), default=0.0)

        if reply_rate > best_rate:
            status = "keep"
            description = f"NEW BEST reply rate {reply_rate}% (prev best: {best_rate}%)"
        elif not evaluated:
            status = "keep"
            description = f"Baseline: {reply_rate}% reply rate"
        else:
            status = "discard"
            description = f"Reply rate {reply_rate}% did not beat best {best_rate}%"

        log(f"  Evaluation: {status} — {description}")

        # Log result
        append_result({
            "experiment": current_experiment,
            "campaign_id": current_campaign_id,
            "subject": state.get("subject", ""),
            "body": state.get("body", "")[:300],
            "sent": sent,
            "opened": opened,
            "replies": replied,
            "reply_rate": reply_rate,
            "open_rate": open_rate,
            "status": status,
            "description": description,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        results = load_results()  # Reload with new entry

        # Pause the old campaign
        try:
            client.pause_campaign(current_campaign_id)
            log(f"  Paused campaign {current_campaign_id}")
        except Exception as e:
            log(f"  Warning: Could not pause campaign: {e}")

    # Step 2: Check if we have fresh leads
    used_emails = get_used_lead_emails(results, client)
    fresh_leads = get_fresh_leads(all_leads, used_emails, config.BATCH_SIZE)

    if len(fresh_leads) < 10:
        log("Not enough fresh leads remaining. Optimization complete.")
        log(f"Used {len(used_emails)} of {len(all_leads)} leads across "
            f"{len(results)} experiments.")
        return

    log(f"Fresh leads available: {len(fresh_leads)}")

    # Step 3: Generate new copy
    next_num = get_next_experiment_number(results)
    log(f"Generating copy for experiment #{next_num}...")

    # Build past results for Claude
    past_for_claude = []
    for r in results:
        past_for_claude.append({
            "experiment": r["experiment"],
            "sent": r["sent"],
            "replies": r["replies"],
            "reply_rate": r["reply_rate"],
            "status": r["status"],
            "subject": r["subject"],
            "body": r.get("body", ""),
        })

    copy = generate_email_copy(next_num, past_for_claude)
    subject = copy["subject"]
    body = copy["body"]

    log(f"  Subject: {subject}")
    log(f"  Body preview: {body[:100]}...")

    # Step 4: Create campaign
    campaign_name = f"[{config.CAMPAIGN_PREFIX}-v{next_num:03d}] {subject[:50]}"
    log(f"Creating campaign: {campaign_name}")

    campaign = client.create_campaign(campaign_name, subject, body, sending_email)
    campaign_id = campaign["id"]
    log(f"  Campaign created: {campaign_id}")

    # Step 5: Add leads
    client.add_leads_to_campaign(campaign_id, fresh_leads)
    log(f"  Added {len(fresh_leads)} leads")

    # Step 6: Activate
    client.activate_campaign(campaign_id)
    log(f"  Campaign activated!")

    # Step 7: Save state
    save_state({
        "experiment": next_num,
        "campaign_id": campaign_id,
        "subject": subject,
        "body": body,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "leads_count": len(fresh_leads),
    })

    log(f"Experiment #{next_num} is live. Next evaluation in {config.MIN_HOURS_BEFORE_EVAL}h.")


def main():
    parser = argparse.ArgumentParser(description="AutoColdMail — Cold email copy optimizer")
    parser.add_argument("--init", metavar="CSV", help="Initialize lead pool from CSV file")
    parser.add_argument("--status", action="store_true", help="Print current status")
    args = parser.parse_args()

    if args.init:
        run_init(args.init)
    elif args.status:
        run_status()
    else:
        run_cycle()


if __name__ == "__main__":
    main()
