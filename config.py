import os

# --- API Keys ---
INSTANTLY_API_KEY = os.environ["INSTANTLY_API_KEY"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]

# --- Instantly API ---
INSTANTLY_BASE_URL = "https://api.instantly.ai"

# --- Campaign Settings ---
CAMPAIGN_PREFIX = "automail"          # All campaigns created by this system start with this
BATCH_SIZE = 200                      # Leads per experiment
DAILY_LIMIT = 50                      # Emails sent per day per campaign
MIN_HOURS_BEFORE_EVAL = 72           # Wait at least 72 hours before evaluating a campaign
MIN_EMAILS_SENT_BEFORE_EVAL = 50     # Need at least 50 sends to evaluate
MAX_ACTIVE_CAMPAIGNS = 2             # Max concurrent campaigns (current + previous)

# --- Email Settings ---
SENDING_SCHEDULE = {
    "schedules": [
        {
            "name": "Weekdays",
            "timing": {"from": "09:00", "to": "17:00"},
            "days": {"0": False, "1": True, "2": True, "3": True, "4": True, "5": True, "6": False},
            "timezone": "America/New_York",
        }
    ]
}

# --- Offer Context (fed to Claude for copy generation) ---
OFFER_CONTEXT = """
You are writing cold emails for Ted Thomas, a 30+ year veteran in tax lien and tax deed investing education.

PRODUCT: Ted Thomas AI Expert Research Program
- A "Done With You" service where a trained Ted Thomas Research Expert, powered by a proprietary AI platform, does the property research FOR the student.
- Student submits a ticket with their budget and target state.
- Within 24-48 hours, they receive a clean one-page summary: best properties, market values, max bids, risk flags.
- This removes the #1 bottleneck: the tedious, grinding research that causes students to stall and never deploy their capital.

TARGET AUDIENCE:
- Existing Ted Thomas students (already bought a course or attended a workshop)
- Age 55-65, looking to supplement retirement income
- Have $50K-$100K to invest
- Live in FL, CA, NY, or TX (80% of customer base)
- Already believe in tax liens/deeds, already educated — they just need the research done
- Workshop attendees are the hottest leads: lowest skepticism, highest awareness

KEY MESSAGING ANGLES:
- "You didn't fail. The research grind failed you."
- Remove the bottleneck so you can finally start doing deals
- Your education isn't collecting dust anymore
- Not selling software — selling a trained expert who uses the software FOR you
- This is for investors, not IT people
- The system is built on Ted's 30 years of methodology, not generic AI

TONE: Direct, confident, no-nonsense. Ted speaks like a seasoned mentor, not a marketer. Short sentences. Conversational. No hype words. No emojis. Think: wise uncle who's made millions and is sharing the shortcut.

CONSTRAINTS:
- Single email (no sequences)
- Must feel personal, not templated
- Subject line must be curiosity-driven but not clickbait
- Keep under 200 words in the body
- Include a soft CTA (reply-based, not link-based) — e.g., "Reply 'READY' and I'll send you the details"
- Use {{firstName}} for personalization
"""

# --- Results File ---
RESULTS_FILE = "results.tsv"
