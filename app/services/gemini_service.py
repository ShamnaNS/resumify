"""
Gemini AI service for resume analysis.

Calls Google Gemini API and returns a fully-populated AnalysisResponse.
Raises on any failure so the caller (analyze_resume wrapper) can fall back
to the existing rule-based mock logic without breaking anything.
"""

import json
import logging
import os
import re
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

# Model to use — flash is fast, cheap, and handles JSON well
GEMINI_MODEL = "gemini-1.5-flash"

# ── Prompt ────────────────────────────────────────────────────────────────
_PROMPT_TEMPLATE = """\
You are an expert resume analyst and ATS specialist.

Analyze the resume below against the job description and return ONLY a single \
valid JSON object — no markdown fences, no explanation, no preamble.

RESUME:
{resume_text}

JOB DESCRIPTION:
{job_description}

Return ONLY valid JSON with EXACTLY these keys:
{{
  "ats_score": <integer 0-100, overall ATS compatibility score>,
  "match_percentage": <float 0-100, how well resume skills match the JD>,
  "skills": [<skills present in BOTH resume and JD>],
  "missing_skills": [<skills required by JD but absent from resume>],
  "strengths": [<3-5 short strings describing resume strengths>],
  "weaknesses": [<2-4 short strings describing resume weaknesses or gaps>],
  "suggestions": [<3-5 specific, actionable improvement suggestions>],
  "detected_role": "<best-fit job title based on resume content>",
  "regenerated_resume": ""
}}

Return ONLY valid JSON. No explanation."""


# ── Helpers ───────────────────────────────────────────────────────────────

def _safe_int(val: Any, default: int = 0, lo: int = 0, hi: int = 100) -> int:
    """Coerce to int within [lo, hi], returning default on failure."""
    try:
        return max(lo, min(hi, int(float(str(val)))))
    except (TypeError, ValueError):
        return default


def _safe_float(val: Any, default: float = 0.0) -> float:
    """Coerce to float within [0, 100], returning default on failure."""
    try:
        return max(0.0, min(100.0, float(str(val))))
    except (TypeError, ValueError):
        return default


def _safe_list(val: Any) -> List[str]:
    """Return a clean list of non-empty strings, or [] on bad input."""
    if isinstance(val, list):
        return [str(item).strip() for item in val if str(item).strip()]
    return []


def _parse_json(raw: str) -> Dict:
    """
    Robustly extract a JSON dict from raw Gemini text.
    Tries three strategies in order:
      1. Direct parse
      2. Strip markdown code fences then parse
      3. Regex-extract the first {...} block then parse
    """
    # 1) Direct parse
    try:
        return json.loads(raw.strip())
    except json.JSONDecodeError:
        pass

    # 2) Strip ``` or ```json fences
    cleaned = re.sub(r"```(?:json)?", "", raw, flags=re.IGNORECASE).strip("` \n")
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # 3) Pull the first outermost {...} block
    match = re.search(r"\{[\s\S]*\}", raw)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not parse JSON from Gemini response. Raw (first 300): {raw[:300]}")


# ── Public API ────────────────────────────────────────────────────────────

def analyze_with_gemini(resume_text: str, job_description: str):
    """
    Call Google Gemini and return a populated AnalysisResponse.

    Raises RuntimeError / any exception on failure so the caller can
    fall back to the mock analysis without crashing.
    """
    # Lazy import — avoids hard failure when package is not installed
    try:
        import google.generativeai as genai
    except ImportError as exc:
        raise RuntimeError(
            "google-generativeai is not installed. "
            "Run: pip install google-generativeai"
        ) from exc

    # Import schemas here to avoid potential circular-import issues
    from app.models.schemas import (
        AnalysisResponse,
        ATSScore,
        KeywordSuggestion,
        Recommendation,
        SkillGap,
    )

    # Read key fresh (supports runtime env injection)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is empty")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(GEMINI_MODEL)

    prompt = _PROMPT_TEMPLATE.format(
        # Trim to stay well within token limits
        resume_text=resume_text[:4000],
        job_description=job_description[:2000],
    )

    logger.info("Calling Gemini API (model=%s) for resume analysis", GEMINI_MODEL)
    response = model.generate_content(prompt)
    raw: str = response.text
    logger.debug("Gemini raw response (first 400 chars): %.400s", raw)

    # ── Parse & validate ──────────────────────────────────────────────
    data = _parse_json(raw)

    ats_overall   = _safe_int(data.get("ats_score"),        default=60)
    match_pct     = _safe_float(data.get("match_percentage"), default=50.0)
    matched       = _safe_list(data.get("skills"))
    missing       = _safe_list(data.get("missing_skills"))
    strengths     = _safe_list(data.get("strengths"))
    weaknesses    = _safe_list(data.get("weaknesses"))
    suggestions   = _safe_list(data.get("suggestions"))
    detected_role = str(data.get("detected_role") or "Software Developer").strip() or "Software Developer"

    # ── Derive sub-scores from the single ATS number Gemini returns ──
    # Small deterministic offsets keep the three bars distinct but coherent.
    format_score  = _safe_int(ats_overall + 5,         lo=0, hi=100)
    keyword_score = _safe_int(int(match_pct * 0.9),    lo=0, hi=100)
    section_score = max(0, ats_overall - 5)

    # Use weaknesses as ATS issues (they describe the same gap)
    ats_issues = [w for w in weaknesses[:3]] if weaknesses else ["No major ATS issues detected"]

    # ── Overall match: weighted blend ───────────────────────────────
    overall_match = max(10, min(95, int(match_pct * 0.6 + ats_overall * 0.4)))

    # ── Summary text ────────────────────────────────────────────────
    total_jd = max(len(matched) + len(missing), 1)
    if match_pct >= 70:
        summary = (
            f"Strong candidate for {detected_role} — {len(matched)} of {total_jd} required skills present. "
            + (f"Focus on adding {', '.join(missing[:2])} to further strengthen the application."
               if missing else "Consider quantifying achievements to stand out further.")
        )
    elif match_pct >= 40:
        summary = (
            f"Moderate match for {detected_role} — {len(matched)} of {total_jd} required skills present. "
            f"Key gaps: {', '.join(missing[:3])}. "
            "Addressing these would significantly improve competitiveness."
        )
    else:
        summary = (
            f"Limited overlap for {detected_role} — only {len(matched)} of {total_jd} required skills found. "
            f"Significant tailoring needed, especially: {', '.join(missing[:3])}."
        )

    # ── Keyword suggestions from missing skills ──────────────────────
    keyword_suggestions: List[KeywordSuggestion] = []
    for i, skill in enumerate(missing[:6]):
        importance = "high" if i < 2 else ("medium" if i < 4 else "low")
        keyword_suggestions.append(KeywordSuggestion(
            keyword=skill,
            importance=importance,
            context=f"Add '{skill}' to your Skills section and weave it into experience bullets",
        ))

    # ── Recommendations: Gemini suggestions + weaknesses ────────────
    recommendations: List[Recommendation] = []
    for i, suggestion in enumerate(suggestions[:5]):
        priority = "high" if i == 0 else ("medium" if i < 3 else "low")
        recommendations.append(Recommendation(
            category="content",
            priority=priority,
            suggestion=suggestion,
            example=None,
        ))
    for weakness in weaknesses[:2]:
        recommendations.append(Recommendation(
            category="improvement",
            priority="medium",
            suggestion=f"Address gap: {weakness}",
            example=None,
        ))
    if not recommendations:
        recommendations.append(Recommendation(
            category="content",
            priority="medium",
            suggestion="Quantify achievements to demonstrate measurable impact",
            example="'Reduced load time by 40%' instead of 'Improved performance'",
        ))

    if not strengths:
        strengths = ["Resume provides a foundation to build upon for this role"]

    logger.info(
        "Gemini analysis complete — role=%s, match=%.1f%%, ats=%d",
        detected_role, match_pct, ats_overall,
    )

    return AnalysisResponse(
        overall_match_score=overall_match,
        summary=summary,
        detected_role=detected_role,
        skill_gap=SkillGap(
            matched_skills=matched,
            missing_skills=missing,
            extra_skills=[],          # Gemini doesn't surface extra skills; kept empty
            match_percentage=match_pct,
        ),
        ats_score=ATSScore(
            overall_score=ats_overall,
            format_score=format_score,
            keyword_score=keyword_score,
            section_score=section_score,
            issues=ats_issues,
        ),
        keyword_suggestions=keyword_suggestions,
        recommendations=recommendations,
        strengths=strengths,
    )
