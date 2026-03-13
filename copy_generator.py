"""Uses Claude API to generate and iterate on cold email copy."""

import json
import anthropic
import config


def _build_history_block(results):
    """Format past experiments for the LLM to learn from."""
    if not results:
        return "No previous experiments yet. This is the first copy variant."

    lines = ["Previous experiments (most recent last):"]
    for r in results:
        lines.append(
            f"  - Experiment #{r['experiment']}: "
            f"sent={r['sent']}, replies={r['replies']}, reply_rate={r['reply_rate']}%, "
            f"status={r['status']}\n"
            f"    Subject: {r['subject']}\n"
            f"    Body preview: {r['body'][:150]}..."
        )
    return "\n".join(lines)


def generate_email_copy(experiment_number, past_results):
    """
    Ask Claude to generate a new cold email variant.
    Returns dict with 'subject' and 'body' keys.
    """
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    history_block = _build_history_block(past_results)

    prompt = f"""You are an expert cold email copywriter optimizing for REPLY RATE.

{config.OFFER_CONTEXT}

EXPERIMENT HISTORY:
{history_block}

YOUR TASK:
Generate experiment #{experiment_number} — a NEW cold email variant.

RULES:
- If there's experiment history, analyze what likely worked or didn't based on reply rates.
- Try a meaningfully different angle, hook, or structure than previous variants.
- Don't just tweak words — change the APPROACH (different pain point, different story, different CTA framing).
- Keep the body under 200 words.
- Use {{{{firstName}}}} for personalization (Instantly merge tag format).
- Subject line: short, curiosity-driven, lowercase feels more personal.
- Body: plain text, no HTML, no links, no images.
- End with a reply-based CTA.

Return ONLY valid JSON with exactly two keys: "subject" and "body". No markdown, no explanation."""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    text = response.content[0].text.strip()
    # Handle potential markdown code fences
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        text = text.rsplit("```", 1)[0]
    return json.loads(text)
