#!/usr/bin/env python3
"""Dry run: generate a Baseline and Challenger email, display side by side."""

import os
import json

# Set keys for this demo run
os.environ.setdefault("INSTANTLY_API_KEY", "demo")
os.environ.setdefault("ANTHROPIC_API_KEY", os.environ.get("ANTHROPIC_API_KEY", ""))

from copy_generator import generate_email_copy

SEPARATOR = "=" * 70

def show_email(label, number, copy):
    print(f"\n{SEPARATOR}")
    print(f"  EXPERIMENT #{number} — {label}")
    print(SEPARATOR)
    print(f"\n  Subject: {copy['subject']}")
    print(f"\n  Body:")
    for line in copy["body"].split("\n"):
        print(f"    {line}")
    print()

def main():
    print("\n" + SEPARATOR)
    print("  AUTOCOLDMAIL DRY RUN — Generating Baseline + Challenger")
    print(SEPARATOR)

    # --- Baseline (no history) ---
    print("\n[1/2] Generating BASELINE (no prior data)...")
    baseline = generate_email_copy(1, [])
    show_email("BASELINE", 1, baseline)

    # --- Challenger (with simulated baseline results) ---
    simulated_history = [
        {
            "experiment": "1",
            "sent": "200",
            "replies": "6",
            "reply_rate": "3.0",
            "status": "keep",
            "subject": baseline["subject"],
            "body": baseline["body"],
        }
    ]

    print("[2/2] Generating CHALLENGER (iterating on baseline with simulated 3% reply rate)...")
    challenger = generate_email_copy(2, simulated_history)
    show_email("CHALLENGER", 2, challenger)

    # --- Summary ---
    print(SEPARATOR)
    print("  COMPARISON SUMMARY")
    print(SEPARATOR)
    print(f"\n  Baseline  subject: {baseline['subject']}")
    print(f"  Challenger subject: {challenger['subject']}")
    print(f"\n  Baseline  body length: {len(baseline['body'])} chars")
    print(f"  Challenger body length: {len(challenger['body'])} chars")
    print(f"\n  Simulated baseline reply rate: 3.0%")
    print(f"  Challenger will attempt to beat this with a different angle.")
    print()

if __name__ == "__main__":
    main()
