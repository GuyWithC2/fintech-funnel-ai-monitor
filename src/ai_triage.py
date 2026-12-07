import json
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"

def generate_executive_briefing(anomalies: list[dict], model: str = "llama3.2") -> str:
    if not anomalies:
        return "All onboarding funnel and transaction metrics are within normal statistical bounds. Zero LLM tokens spent."

    prompt = f"""
You are a Senior Fintech Operations & Risk Analyst. 
Review the following statistically verified anomalies detected in our European payment & onboarding pipeline:

{json.dumps(anomalies, indent=2)}

Write a concise, actionable Slack/Executive Triage Briefing (under 200 words) with:
1. **Executive Summary**: One-sentence impact statement.
2. **Probable Root Causes**: Specific fintech hypotheses (e.g., third-party KYC vendor API timeout, account takeover/money mule cash-out pattern).
3. **Immediate Next Steps**: Concrete actions for Product, Risk, and Vendor Ops teams.
Do not invent numbers not present in the JSON above.
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=30
        )
        response.raise_for_status()
        return response.json().get("response", "No response from local model.")
    except Exception as e:
        # Clean fallback if reviewer runs dashboard without Ollama active
        return (
            f"**[Offline Fallback - Ollama Not Detected]**\n\n"
            f"Detected {len(anomalies)} statistical anomalies requiring immediate review:\n"
            + "\n".join([f"- **{a['date']} | {a['metric']}**: Observed {a['observed_value']} vs baseline {a['baseline_avg']} (Z-score: {a['z_score']})" for a in anomalies])
        )