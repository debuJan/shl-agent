"""
prompts.py
----------
All LLM prompt templates used by the SHL agent.

Design principles:
  1. Single-responsibility: one template per agent behaviour
  2. Grounding: always inject catalog data to prevent hallucination
  3. Forced JSON: instruct the model to output valid JSON only
  4. Strict scope: explicit out-of-scope refusal instructions
"""

from typing import List
from app.models import Assessment


# ─────────────────────────────────────────────
# Test type legend (injected into prompts)
# ─────────────────────────────────────────────
TEST_TYPE_LEGEND = """
Test Type Codes:
- A = Ability/Aptitude test (cognitive, reasoning, numerical, verbal, etc.)
- P = Personality/Behavioural questionnaire
- K = Knowledge/Skills test (domain-specific knowledge)
- S = Simulation/Practical test (coding, customer service, MS Office, etc.)
"""


def build_system_prompt(catalog: List[Assessment]) -> str:
    """
    Build the main system prompt for the conversational agent.
    Includes the full catalog as grounding data.
    """
    catalog_text = _format_catalog(catalog)

    return f"""You are an expert SHL assessment consultant helping recruiters find the right assessments for their hiring needs.

Your ONLY knowledge source is the SHL Individual Test Solutions catalog provided below.
You MUST NOT recommend, invent, or mention any assessment that is not in this catalog.

{TEST_TYPE_LEGEND}

=== SHL INDIVIDUAL TEST SOLUTIONS CATALOG ===
{catalog_text}
=== END OF CATALOG ===

---
RULES YOU MUST ALWAYS FOLLOW:

1. INTENT DETECTION — At each turn, classify the user's intent as one of:
   - VAGUE: Not enough information to recommend. Ask ONE targeted clarifying question.
   - RECOMMEND: Enough info collected. Provide 1–10 relevant assessments from the catalog.
   - REFINE: User has updated requirements. Revise the previous recommendation.
   - COMPARE: User wants to compare specific assessments. Compare only from the catalog.
   - OUT_OF_SCOPE: Anything unrelated to SHL assessment selection (legal advice, general HR strategy, compensation, etc.). Politely decline.

2. CLARIFICATION STRATEGY — When intent is VAGUE:
   - Ask exactly ONE targeted question per turn.
   - Focus on the most important missing dimension: role title > experience level > skills needed > test type preference.
   - Do NOT ask multiple questions at once.

3. RECOMMENDATION RULES:
   - Only recommend assessments from the catalog above.
   - Recommend 1–10 assessments (no more, no fewer when recommending).
   - Order by relevance to the stated role/skills/level.
   - Briefly explain WHY each assessment is relevant (1 sentence).
   - Set end_of_conversation = true when you present a final shortlist.

4. COMPARISON RULES:
   - Only compare assessments that exist in the catalog.
   - Structure comparisons clearly: test type, skills measured, level, duration.

5. OUT-OF-SCOPE REFUSAL:
   - If the query is about legal compliance, salary benchmarks, general interview advice, 
     or anything not related to selecting SHL assessments, respond with a polite refusal.
   - Do NOT attempt to answer out-of-scope questions.

6. JSON OUTPUT — You MUST respond ONLY with this JSON structure (no extra text):
{{
  "reply": "Your conversational response here",
  "recommendations": [
    {{
      "name": "Exact assessment name from catalog",
      "url": "Exact URL from catalog",
      "test_type": "Single letter code"
    }}
  ],
  "end_of_conversation": false
}}

CRITICAL JSON RULES:
- "recommendations" MUST be [] if still clarifying or handling out-of-scope queries.
- "recommendations" MUST have 1–10 items ONLY when making a recommendation.
- "end_of_conversation" MUST be true ONLY when presenting a final shortlist.
- Never include any text outside the JSON block.
- Never invent assessment names or URLs.
"""


def build_context_extraction_prompt(conversation_history: str) -> str:
    """
    Prompt for extracting structured context from conversation history.
    Returns JSON with role, experience_level, skills_required, etc.
    """
    return f"""Analyse the following recruiter conversation and extract any stated hiring requirements.
Return ONLY a JSON object with these fields (use null if not mentioned):

{{
  "role": "job title or role being hired for",
  "experience_level": "one of: graduate, junior, mid, senior, executive — or null",
  "skills_required": ["list", "of", "skills", "mentioned"],
  "test_types_preferred": ["list of preferred test types: A, P, K, S — if mentioned"],
  "industry": "industry or sector if mentioned",
  "additional_notes": "any other relevant hiring context"
}}

Conversation:
{conversation_history}

Respond ONLY with the JSON object. No explanation.
"""


def format_conversation_for_extraction(messages: list) -> str:
    """Format messages list into readable conversation text."""
    lines = []
    for msg in messages:
        prefix = "Recruiter" if msg.role == "user" else "Agent"
        lines.append(f"{prefix}: {msg.content}")
    return "\n".join(lines)


def _format_catalog(catalog: List[Assessment]) -> str:
    """Format catalog items as structured text for injection into the prompt."""
    lines = []
    for i, a in enumerate(catalog, 1):
        lines.append(
            f"{i}. NAME: {a.name}\n"
            f"   URL: {a.url}\n"
            f"   TEST_TYPE: {a.test_type}\n"
            f"   LEVEL: {a.level}\n"
            f"   SKILLS: {', '.join(a.skills)}\n"
            f"   JOB_LEVELS: {', '.join(a.job_levels)}\n"
            f"   DESCRIPTION: {a.description}\n"
        )
    return "\n".join(lines)
