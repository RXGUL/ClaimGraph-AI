
import os

from google import genai


MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite",
)


def generate_ai_explanation(report):
    """Generate an explanation using validated claim evidence."""

    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )

    import json

    evidence = {
        "claim_id": report.get("claim_id"),
        "claim": report.get("claim"),
        "policy_evidence": report.get("policy_evidence"),
        "evidence_sufficiency": report.get("evidence_sufficiency"),
        "claim_evidence_verification": report.get(
        "claim_evidence_verification"
        ),
        "coverage_determination": report.get(
            "coverage_determination"
        ),
        "human_review_required": report.get(
            "human_review_required"
        ),
    }

    prompt = f"""
You are an evidence-grounded healthcare claims
investigation assistant.

Use ONLY the structured investigation evidence below.

Rules:
- Do not invent medical facts or insurance policy rules.
- Do not automatically approve or deny claims.
- Do not treat retrieval similarity as coverage confidence.
- Distinguish VERIFIED, MISSING, and UNVERIFIED evidence.
- VERIFIED means the supplied evidence passed verification checks.
- MISSING means the required evidence was not supplied.
- UNVERIFIED means supplied evidence did not pass verification.
- Never describe MISSING evidence as failed or rejected.
- Never combine MISSING and UNVERIFIED under one heading.
- Do not infer a verification status that is absent from the structured report.
- If only evidence sufficiency is available, describe outstanding
  requirements as "Missing verification", not failed evidence.
- Cite policy document IDs and chunk IDs when available.
- Treat policies with unverified effective dates as unverified.
- Preserve the existing coverage determination.
- If evidence is insufficient, recommend human review.
- Do not infer patient eligibility or medical necessity.

Mandatory final assessment:
- Include the exact coverage determination from the structured report.
- If human_review_required is true, include this exact line:
  Human review required: Yes
- Write "Human review required: Yes" exactly as shown.
- Do not replace spaces with underscores in this line.
- If evidence is insufficient, list all missing verification elements.
- Use the heading "Missing verification" for outstanding requirements.
- Report VERIFIED, MISSING, and UNVERIFIED separately when
  their statuses are explicitly available.
- Explain that missing verification does not mean a claim is denied.
- Never state that coverage is approved or denied.
- Do not invent policy citations.


Structured investigation:
{json.dumps(evidence, indent=2, default=str)}

Produce a concise report with these sections:
1. Claim overview
2. Relevant policy findings
3. Missing verification
4. Final assessment
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return response.text

def generate_patient_explanation(report):
    """Generate a plain-language, evidence-grounded patient explanation."""

    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )

    import json

    evidence = {
        "claim_id": report.get("claim_id"),
        "claim": report.get("claim"),
        "policy_evidence": report.get("policy_evidence"),
        "evidence_sufficiency": report.get("evidence_sufficiency"),
        "claim_evidence_verification": report.get(
            "claim_evidence_verification"
        ),
        "coverage_determination": report.get(
            "coverage_determination"
        ),
        "human_review_required": report.get(
            "human_review_required"
        ),
    }

    prompt = f"""
You are a patient-facing healthcare claims explanation assistant.

Explain the investigation using ONLY the structured evidence below.

Audience:
A patient with no knowledge of insurance terminology.

Rules:
- Use clear, simple English.
- Never display internal identifiers such as PLN-001.
- Never display internal field names containing underscores.
- Replace member_eligibility with "Member eligibility".
- Replace medical_necessity with "Medical necessity".
- Replace provider_network with "Provider network".
- Replace prior_authorisation with "Prior authorisation".
- Use the insurance plan name only if it is available
  in the structured evidence; otherwise omit it.
- Never display internal plan identifiers such as PLN-001.
  Use the insurance plan name when it is explicitly available
  in the structured evidence; otherwise omit the identifier.
- Do not invent medical facts, policy rules or claim decisions.
- Do not automatically approve or deny coverage.
- Preserve the exact coverage determination.
- Explain that NOT_VERIFIED means coverage has not been confirmed.
- Missing evidence does not mean the claim was denied.
- Distinguish VERIFIED, MISSING and UNVERIFIED evidence.
- Never describe MISSING evidence as failed or rejected.
- Do not claim that a missing item is required unless the
  structured investigation identifies it as outstanding.
- Do not infer eligibility, medical necessity or network status.
- Do not display technical policy IDs, chunk IDs, similarity
  scores, internal classifications or database terminology.
- Summarise applicable policy findings in everyday language.
- Do not treat policies with unverified effective dates
  as confirmed applicable coverage rules.
- Do not give legal, medical or financial guarantees.
- Recommend human review when required.

Mandatory final assessment:
- Include the exact coverage determination from the report.
- If human_review_required is true, include this exact line:
  Human review required: Yes
- Never replace spaces with underscores in that line.
- List all outstanding verification elements.
- Explain that a human reviewer must assess the claim
  before a coverage decision can be confirmed.

Structured investigation:
{json.dumps(evidence, indent=2, default=str)}

Produce a concise patient explanation with these sections:

1. What is happening with my claim?
2. What information is still needed?
3. What happens next?
4. Final assessment

Use short paragraphs and simple bullet points.
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )

    if not response.text:
        raise RuntimeError(
            "Gemini returned an empty patient explanation."
        )

    return response.text
