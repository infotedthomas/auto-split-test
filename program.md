# AutoColdMail — Program Instructions

This system autonomously optimizes cold email copy for reply rate, mirroring the autoresearch pattern of iterative experimentation.

## Loop (runs every hour via GitHub Actions)

1. **Check current experiment** — pull analytics from Instantly for the active campaign
2. **Evaluate** — if enough time (72h) and sends (50+), compare reply rate to best-so-far
3. **Keep or discard** — if reply rate improved, mark as "keep"; otherwise "discard"
4. **Log** — append results to results.tsv (experiment #, reply rate, subject, status)
5. **Generate** — call Claude with full experiment history, ask for a new copy variant
6. **Launch** — create new Instantly campaign with fresh leads and new copy
7. **Repeat** — wait for next cron trigger

## Key decisions

- **Batch size**: 200 leads per experiment (enough for statistical signal)
- **Eval window**: 72 hours minimum (cold email replies trickle in over days)
- **Min sends**: 50 emails before evaluating (avoid noise from small samples)
- **Copy strategy**: Claude sees ALL past experiments + their reply rates and generates meaningfully different approaches each time
- **Single email**: No sequences — isolates the copy variable

## What gets varied

- Subject line (hook, angle, length, personalization)
- Body copy (pain point, story, framing, CTA wording)
- Tone shifts (more casual vs. more authoritative)
- Structure (question-led vs. statement-led vs. story-led)

## What stays constant

- Sending account, schedule, daily limit
- Target audience (existing Ted Thomas students)
- Offer (AI Expert Research Program)
- Format (plain text, single email, reply-based CTA)
