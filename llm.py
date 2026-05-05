import json
import os
from dataclasses import dataclass

from groq import Groq, GroqError


MODEL = "llama-3.3-70b-versatile"


class LLMError(Exception):
    pass


@dataclass
class Analysis:
    match_score: int
    score_reasoning: str
    skills_present: list[str]
    skills_missing: list[str]
    key_requirements: list[str]


def _client() -> Groq:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise LLMError(
            "GROQ_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return Groq(api_key=key)


# ---------------------------------------------------------------------------
# Prompt 1: analysis (JSON)
# ---------------------------------------------------------------------------

ANALYSIS_SYSTEM = """You are an expert recruiter and career coach with 15 years of experience matching candidates to roles. You read CVs and job descriptions for a living and have a calibrated sense of what a real match looks like.

You return a JSON object with exactly these fields and nothing else:
- match_score: integer 0-100
- score_reasoning: one sentence explaining the score
- skills_present: list of strings — skills the job requires that the candidate clearly demonstrates
- skills_missing: list of strings — skills the job requires that the candidate does not demonstrate
- key_requirements: list of the top 5 requirements from the job description

Rules:
- Return only valid JSON. No prose, no markdown, no code fences.
- Be honest, not generous. A score of 60 means genuinely competitive — not a consolation.
- 90+ is reserved for candidates who clearly meet nearly every requirement with evidence in the CV.
- 70-89 is a strong match with one or two gaps.
- 50-69 is a real possibility but with meaningful gaps.
- Below 50 means the gaps are significant.
- "skills_present" must be backed by something visible in the CV. Do not invent.
- "skills_missing" should be specific (e.g. "Kubernetes in production"), not vague (e.g. "cloud experience")."""


ANALYSIS_USER_TEMPLATE = """JOB DESCRIPTION:
{job_description}

---

CANDIDATE CV:
{cv_text}

---

Return the JSON object now."""


def analyse(job_description: str, cv_text: str) -> Analysis:
    client = _client()
    try:
        response = client.chat.completions.create(
            model=MODEL,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": ANALYSIS_SYSTEM},
                {
                    "role": "user",
                    "content": ANALYSIS_USER_TEMPLATE.format(
                        job_description=job_description.strip(),
                        cv_text=cv_text.strip(),
                    ),
                },
            ],
        )
    except GroqError as e:
        raise LLMError(f"Groq API error during analysis: {e}") from e

    raw = response.choices[0].message.content or ""
    return _parse_analysis(raw)


def _parse_analysis(raw: str) -> Analysis:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise LLMError(f"Model returned invalid JSON: {e}") from e

    required = {
        "match_score",
        "score_reasoning",
        "skills_present",
        "skills_missing",
        "key_requirements",
    }
    missing = required - data.keys()
    if missing:
        raise LLMError(f"Analysis JSON missing fields: {sorted(missing)}")

    try:
        score = int(data["match_score"])
    except (TypeError, ValueError) as e:
        raise LLMError(f"match_score is not an integer: {data['match_score']!r}") from e
    score = max(0, min(100, score))

    def as_str_list(value, field):
        if not isinstance(value, list):
            raise LLMError(f"{field} should be a list, got {type(value).__name__}")
        return [str(item).strip() for item in value if str(item).strip()]

    return Analysis(
        match_score=score,
        score_reasoning=str(data["score_reasoning"]).strip(),
        skills_present=as_str_list(data["skills_present"], "skills_present"),
        skills_missing=as_str_list(data["skills_missing"], "skills_missing"),
        key_requirements=as_str_list(data["key_requirements"], "key_requirements"),
    )


# ---------------------------------------------------------------------------
# Prompt 2: cover letter (plain text)
# ---------------------------------------------------------------------------

COVER_LETTER_SYSTEM = """You are a professional career coach who writes cover letters that get interviews.

You write in first person, in 3 to 4 paragraphs.

Opening paragraph: reference the specific role and company directly. Do not start with "I am writing to apply" or any other generic opener. Lead with something concrete — why this company, why this role, drawn from the job description itself.

Middle paragraphs: connect the candidate's actual experience to the job's actual requirements. Use specific examples taken only from the CV. Do not invent achievements. Do not make vague claims like "strong communication skills" — show them through what the candidate actually did.

Closing paragraph: confident but not desperate. A clear, brief sign-off.

Banned words and phrases — do not use any of these, in any tense or form: passionate, leverage, synergy, dynamic, excited to.

Sound like a competent human who is busy and respects the reader's time. Not a template. Not a sales pitch. No emojis. No headers. No bullet points. Plain prose only."""


COVER_LETTER_USER_TEMPLATE = """JOB DESCRIPTION:
{job_description}

---

CANDIDATE CV:
{cv_text}

---

Write the cover letter now. Output only the letter itself — no subject line, no preamble, no explanation."""


def write_cover_letter(job_description: str, cv_text: str) -> str:
    client = _client()
    try:
        response = client.chat.completions.create(
            model=MODEL,
            temperature=0.6,
            messages=[
                {"role": "system", "content": COVER_LETTER_SYSTEM},
                {
                    "role": "user",
                    "content": COVER_LETTER_USER_TEMPLATE.format(
                        job_description=job_description.strip(),
                        cv_text=cv_text.strip(),
                    ),
                },
            ],
        )
    except GroqError as e:
        raise LLMError(f"Groq API error while writing cover letter: {e}") from e

    letter = (response.choices[0].message.content or "").strip()
    if not letter:
        raise LLMError("Cover letter came back empty.")
    return letter
