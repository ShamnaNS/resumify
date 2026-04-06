"""
Analysis service with optimized Smart Role Detection and
role-specific Resume Regeneration.

Primary path: Google Gemini API (when GEMINI_API_KEY is set).
Fallback path: Rule-based mock logic (always available, no API required).
"""

import hashlib
import logging
import os
import re
from typing import Dict, List, Set, Tuple

from app.models.schemas import (
    AnalysisResponse,
    ATSScore,
    KeywordSuggestion,
    Recommendation,
    RegenerateResponse,
    SkillGap,
)

logger = logging.getLogger(__name__)

# ── Skill dictionary (keyword -> canonical name) ─────────────────────
SKILL_CATALOG = {
    # Programming languages
    "python": "Python", "java": "Java", "javascript": "JavaScript",
    "typescript": "TypeScript", "c++": "C++", "c#": "C#", "go": "Go",
    "golang": "Go", "rust": "Rust", "ruby": "Ruby", "php": "PHP",
    "swift": "Swift", "kotlin": "Kotlin", "scala": "Scala", "r": "R",
    "sql": "SQL", "html": "HTML", "css": "CSS",
    # Frameworks & libraries
    "react": "React", "reactjs": "React", "react.js": "React",
    "angular": "Angular", "vue": "Vue.js", "vuejs": "Vue.js",
    "node": "Node.js", "nodejs": "Node.js", "node.js": "Node.js",
    "express": "Express.js", "django": "Django", "flask": "Flask",
    "fastapi": "FastAPI", "spring": "Spring Boot",
    "nextjs": "Next.js", "next.js": "Next.js",
    ".net": ".NET", "dotnet": ".NET",
    "tensorflow": "TensorFlow", "pytorch": "PyTorch", "keras": "Keras",
    "pandas": "Pandas", "numpy": "NumPy", "scikit-learn": "Scikit-learn",
    # Cloud & DevOps
    "aws": "AWS", "amazon web services": "AWS",
    "azure": "Azure", "gcp": "GCP", "google cloud": "GCP",
    "docker": "Docker", "kubernetes": "Kubernetes", "k8s": "Kubernetes",
    "terraform": "Terraform", "jenkins": "Jenkins", "ci/cd": "CI/CD",
    "cicd": "CI/CD", "github actions": "GitHub Actions", "git": "Git",
    "linux": "Linux",
    # Data & databases
    "mongodb": "MongoDB", "postgresql": "PostgreSQL", "postgres": "PostgreSQL",
    "mysql": "MySQL", "redis": "Redis", "elasticsearch": "Elasticsearch",
    "kafka": "Apache Kafka", "spark": "Apache Spark",
    "snowflake": "Snowflake", "bigquery": "BigQuery",
    # AI/ML
    "machine learning": "Machine Learning", "deep learning": "Deep Learning",
    "nlp": "NLP", "natural language processing": "NLP",
    "computer vision": "Computer Vision", "llm": "LLM",
    "generative ai": "Generative AI", "data science": "Data Science",
    # Soft skills & methodologies
    "agile": "Agile", "scrum": "Scrum", "jira": "Jira",
    "project management": "Project Management",
    "leadership": "Leadership", "communication": "Communication",
    "problem solving": "Problem Solving",
    "rest": "REST APIs", "restful": "REST APIs",
    "graphql": "GraphQL", "microservices": "Microservices",
    "api": "API Development",
}

ATS_SECTIONS = [
    "summary", "objective", "experience", "work experience",
    "education", "skills", "projects", "certifications", "contact",
]


# =====================================================================
#  OPTIMIZED SMART ROLE DETECTION
# =====================================================================

ROLE_FINGERPRINTS: Dict[str, Dict[str, float]] = {
    "Data Scientist": {
        "Python": 2, "R": 3, "Machine Learning": 4, "Deep Learning": 3,
        "Data Science": 5, "Pandas": 3, "NumPy": 3, "Scikit-learn": 3,
        "TensorFlow": 2, "PyTorch": 2, "SQL": 2, "Apache Spark": 3,
        "NLP": 3, "Computer Vision": 2, "BigQuery": 2, "Snowflake": 2,
    },
    "ML Engineer": {
        "Python": 2, "Machine Learning": 4, "Deep Learning": 4,
        "TensorFlow": 4, "PyTorch": 4, "Keras": 3, "Docker": 2,
        "Kubernetes": 2, "AWS": 1, "CI/CD": 2,
        "NLP": 3, "Computer Vision": 3, "LLM": 4, "Generative AI": 4,
    },
    "Frontend Developer": {
        "JavaScript": 4, "TypeScript": 3, "React": 5, "Angular": 4,
        "Vue.js": 4, "HTML": 3, "CSS": 4, "Next.js": 3,
        "REST APIs": 1, "GraphQL": 2, "Git": 1,
    },
    "Backend Developer": {
        "Python": 2, "Java": 3, "Go": 3, "Node.js": 2,
        "Django": 4, "Flask": 3, "FastAPI": 4, "Express.js": 3,
        "Spring Boot": 4, "PostgreSQL": 3, "MySQL": 3, "MongoDB": 2,
        "Redis": 3, "REST APIs": 4, "Microservices": 3, "Docker": 2,
        "SQL": 3, "Apache Kafka": 3, "GraphQL": 2,
    },
    "Full Stack Developer": {
        "JavaScript": 3, "TypeScript": 3, "Python": 2, "React": 3,
        "Angular": 3, "Vue.js": 3, "Node.js": 3, "Express.js": 3,
        "Next.js": 3, "Django": 2, "PostgreSQL": 2, "MongoDB": 2,
        "REST APIs": 3, "Docker": 2, "Git": 1, "HTML": 2, "CSS": 2,
        "AWS": 2, "GraphQL": 2,
    },
    "DevOps Engineer": {
        "Docker": 5, "Kubernetes": 5, "AWS": 4, "Azure": 3, "GCP": 3,
        "Terraform": 5, "Jenkins": 3, "CI/CD": 5, "GitHub Actions": 3,
        "Linux": 3, "Python": 1, "Git": 2, "Microservices": 2,
    },
    "Mobile Developer": {
        "Swift": 5, "Kotlin": 5, "React": 3, "JavaScript": 2,
        "TypeScript": 2, "Java": 2, "REST APIs": 2, "Git": 1,
    },
}

# Bonus combos: if BOTH skills are present, add extra score to a role
ROLE_COMBO_BONUSES = {
    "Data Scientist": [
        ({"Python", "Machine Learning"}, 5),
        ({"Python", "Pandas"}, 4),
        ({"Pandas", "NumPy"}, 3),
        ({"Machine Learning", "Data Science"}, 4),
        ({"SQL", "Pandas"}, 3),
        ({"TensorFlow", "Keras"}, 3),
        ({"R", "Data Science"}, 4),
    ],
    "ML Engineer": [
        ({"Python", "Machine Learning"}, 3),
        ({"TensorFlow", "PyTorch"}, 4),
        ({"Deep Learning", "Machine Learning"}, 5),
        ({"Docker", "Machine Learning"}, 4),
        ({"LLM", "Generative AI"}, 5),
        ({"Kubernetes", "Docker"}, 3),
    ],
    "Frontend Developer": [
        ({"React", "JavaScript"}, 5),
        ({"TypeScript", "React"}, 5),
        ({"HTML", "CSS"}, 4),
        ({"JavaScript", "HTML"}, 3),
        ({"Angular", "TypeScript"}, 4),
        ({"Vue.js", "JavaScript"}, 4),
        ({"Next.js", "React"}, 4),
    ],
    "Backend Developer": [
        ({"Node.js", "REST APIs"}, 5),
        ({"Python", "Django"}, 5),
        ({"Java", "Spring Boot"}, 5),
        ({"PostgreSQL", "SQL"}, 3),
        ({"Docker", "Microservices"}, 4),
        ({"REST APIs", "Microservices"}, 4),
        ({"FastAPI", "Python"}, 4),
    ],
    "Full Stack Developer": [
        ({"React", "Node.js"}, 6),
        ({"JavaScript", "Python"}, 4),
        ({"React", "Django"}, 5),
        ({"React", "Express.js"}, 5),
        ({"HTML", "Node.js"}, 3),
        ({"Angular", "Node.js"}, 5),
        ({"Next.js", "Node.js"}, 5),
        ({"MongoDB", "React"}, 4),
    ],
    "DevOps Engineer": [
        ({"Docker", "Kubernetes"}, 6),
        ({"AWS", "Terraform"}, 5),
        ({"CI/CD", "Docker"}, 5),
        ({"Jenkins", "Docker"}, 4),
        ({"Linux", "AWS"}, 3),
    ],
    "Mobile Developer": [
        ({"Swift", "Kotlin"}, 5),
        ({"React", "JavaScript"}, 2),  # lower — React Native signal is weaker
    ],
}


def _detect_role(skills: List[str]) -> str:
    """Optimized role detection with weighted fingerprints + combo bonuses."""
    skill_set = set(skills)
    scores: Dict[str, float] = {}

    for role, fingerprint in ROLE_FINGERPRINTS.items():
        # Base score from individual skills
        base = sum(w for s, w in fingerprint.items() if s in skill_set)

        # Combo bonuses
        combo = 0
        for combo_skills, bonus in ROLE_COMBO_BONUSES.get(role, []):
            if combo_skills.issubset(skill_set):
                combo += bonus

        # Coverage penalty: if candidate has < 20% of fingerprint, penalize
        matched_count = sum(1 for s in fingerprint if s in skill_set)
        coverage = matched_count / max(len(fingerprint), 1)
        penalty = 1.0 if coverage >= 0.2 else 0.5

        scores[role] = (base + combo) * penalty

    if not scores or max(scores.values()) == 0:
        return "General Software Developer"

    return max(scores, key=scores.get)


# =====================================================================
#  ROLE-SPECIFIC RESUME REGENERATION
# =====================================================================

ROLE_SUMMARIES: Dict[str, str] = {
    "Data Scientist": (
        "Analytical and detail-oriented professional with deep expertise in {skills}. "
        "Experienced in designing experiments, building predictive models, and extracting "
        "actionable insights from large-scale datasets. Adept at translating complex "
        "statistical findings into clear business recommendations that drive measurable outcomes."
    ),
    "ML Engineer": (
        "Results-oriented engineer specializing in {skills}. "
        "Proven ability to design, train, and deploy production-grade machine learning pipelines "
        "at scale. Skilled at bridging research and engineering to deliver reliable, "
        "performant systems that create real-world impact."
    ),
    "Frontend Developer": (
        "Creative and detail-driven developer proficient in {skills}. "
        "Focused on building responsive, accessible, and performant user interfaces. "
        "Strong eye for design with a consistent track record of improving user engagement, "
        "page load times, and overall user experience."
    ),
    "Backend Developer": (
        "Experienced software engineer with strong expertise in {skills}. "
        "Skilled in designing scalable APIs, optimizing database performance, and building "
        "distributed systems. Committed to writing clean, testable code and maintaining "
        "high availability in production environments."
    ),
    "Full Stack Developer": (
        "Versatile software developer skilled in {skills}. "
        "Comfortable working across the entire stack from interactive UIs to robust backend services. "
        "Proven ability to ship features end-to-end, mentor team members, and make pragmatic "
        "architectural decisions under real-world constraints."
    ),
    "DevOps Engineer": (
        "Infrastructure-focused engineer with hands-on experience in {skills}. "
        "Dedicated to automating infrastructure, streamlining deployment pipelines, and ensuring "
        "99.9%+ uptime. Experienced in container orchestration, infrastructure-as-code, "
        "and building self-healing production systems."
    ),
    "Mobile Developer": (
        "Mobile-focused developer experienced in {skills}. "
        "Passionate about crafting smooth, native-quality mobile experiences with a track "
        "record of shipping apps with high user ratings, optimized performance, and "
        "intuitive user flows."
    ),
}

ROLE_BULLET_TEMPLATES: Dict[str, List[Tuple[str, str]]] = {
    "Data Scientist": [
        (r"\b[Bb]uilt (?:an? )?model\b", "Developed predictive model achieving 94% precision, enabling data-driven decision-making across 3 business units"),
        (r"\b[Aa]nalyz\w+\b", "Conducted in-depth statistical analysis on 1M+ records, uncovering trends that increased revenue by 12%"),
        (r"\b[Ww]orked on\s+data\b", "Led end-to-end data pipeline development, reducing ETL processing time by 65%"),
        (r"\b[Cc]leaned data\b", "Engineered automated data cleaning pipeline processing 500K+ records daily with 99.5% accuracy"),
    ],
    "ML Engineer": [
        (r"\b[Bb]uilt (?:an? )?model\b", "Designed and deployed production model serving 50K+ predictions/day with sub-100ms latency"),
        (r"\b[Tt]rained\b", "Fine-tuned transformer model on domain-specific data, improving F1 score by 22% over baseline"),
        (r"\b[Ww]orked on\s+(?:ml|ai|machine)\b", "Architected end-to-end training pipeline with automated retraining, monitoring, and A/B testing"),
        (r"\b[Dd]eployed\b", "Deployed models to production via containerized infrastructure with CI/CD, achieving 99.9% uptime"),
    ],
    "Frontend Developer": [
        (r"\b[Bb]uilt (?:an? )?(?:ui|interface|page|component)\b", "Developed responsive UI components achieving 98 Lighthouse performance score and WCAG 2.1 AA compliance"),
        (r"\b[Dd]esigned\b", "Designed and implemented pixel-perfect interfaces, increasing user engagement by 35%"),
        (r"\b[Ww]orked on\s+(?:frontend|ui|ux)\b", "Led frontend architecture migration, reducing bundle size by 40% and improving load time by 2 seconds"),
        (r"\b[Ff]ixed\b", "Resolved critical rendering bugs across 5 browser targets, reducing user-reported issues by 60%"),
    ],
    "Backend Developer": [
        (r"\b[Bb]uilt (?:an? )?API\b", "Architected RESTful API serving 100K+ requests/day with sub-50ms p99 latency"),
        (r"\b[Bb]uilt (?:an? )?(?:service|system)\b", "Designed microservice handling 2M+ daily transactions with 99.99% uptime"),
        (r"\b[Ww]orked on\s+(?:backend|server|api)\b", "Led backend re-architecture, reducing response times by 60% and server costs by 30%"),
        (r"\b[Oo]ptimiz\w+\b", "Optimized database queries, reducing average query time from 800ms to 45ms"),
    ],
    "Full Stack Developer": [
        (r"\b[Bb]uilt (?:an? )?(?:app|application|website|platform)\b", "Developed full-stack web application serving 10K+ monthly active users with React frontend and Node.js backend"),
        (r"\b[Ww]orked on\b", "Spearheaded feature development across frontend and backend, shipping 15+ features per sprint"),
        (r"\b[Dd]eployed\b", "Established CI/CD pipeline, reducing release cycle from 2 weeks to same-day delivery"),
    ],
    "DevOps Engineer": [
        (r"\b[Ss]et up\b", "Provisioned and managed cloud infrastructure supporting 50+ microservices using Terraform"),
        (r"\b[Dd]eployed\b", "Implemented zero-downtime deployment strategy, reducing release failures by 90%"),
        (r"\b[Ww]orked on\b", "Designed observability stack with Prometheus and Grafana, reducing MTTR from 4 hours to 15 minutes"),
    ],
    "Mobile Developer": [
        (r"\b[Bb]uilt (?:an? )?app\b", "Developed native mobile app with 4.8-star rating and 50K+ downloads"),
        (r"\b[Ww]orked on\b", "Led mobile feature development, reducing crash rate by 75% and improving session time by 40%"),
    ],
}

GENERAL_BULLET_UPGRADES = [
    (r"\b[Bb]uilt (?:an? )?API\b", "Architected and deployed a scalable REST API handling 10K+ requests/day"),
    (r"\b[Bb]uilt (?:an? )?website\b", "Designed and developed a responsive web application serving 5K+ monthly active users"),
    (r"\b[Bb]uilt (?:an? )?app(?:lication)?\b", "Engineered a full-stack application with modern architecture and comprehensive test coverage"),
    (r"\b[Bb]uilt (?:an? )?dashboard\b", "Developed an interactive analytics dashboard, reducing reporting time by 60%"),
    (r"\b[Bb]uilt (?:an? )?model\b", "Developed and deployed a production model achieving 92% accuracy on validation data"),
    (r"\b[Bb]uilt (?:an? )?system\b", "Architected and implemented a distributed system processing 50K+ events/day"),
    (r"\b[Cc]reated (?:an? )?database\b", "Designed and optimized a database schema supporting 100K+ records with sub-second queries"),
    (r"\b[Ww]orked on\b", "Spearheaded development of"),
    (r"\b[Hh]elped with\b", "Collaborated cross-functionally to deliver"),
    (r"\b[Rr]esponsible for\b", "Led end-to-end ownership of"),
    (r"\b[Dd]id testing\b", "Implemented comprehensive test suites achieving 85%+ code coverage"),
    (r"\b[Ff]ixed bugs\b", "Diagnosed and resolved critical production issues, reducing error rate by 40%"),
    (r"\b[Ww]rote code\b", "Developed clean, maintainable code following SOLID principles and best practices"),
    (r"\b[Mm]anaged team\b", "Led a cross-functional team of 5+ engineers, delivering projects 15% ahead of schedule"),
    (r"\b[Ii]mproved performance\b", "Optimized system performance, reducing latency by 45% and improving throughput by 3x"),
    (r"\b[Dd]eployed\b", "Orchestrated production deployment via CI/CD pipeline with zero-downtime rollout"),
    (r"\b[Tt]rained model\b", "Engineered and fine-tuned predictive model, improving baseline accuracy by 18%"),
    (r"\b[Dd]esigned UI\b", "Designed intuitive user interfaces, increasing user engagement by 25%"),
    (r"\b[Mm]ade reports\b", "Developed automated reporting dashboards, saving 10+ hours/week of manual work"),
]


def _upgrade_bullet(line: str, role: str) -> str:
    """Enhance a bullet point with role-specific upgrades first, then general."""
    upgraded = line

    for pattern, replacement in ROLE_BULLET_TEMPLATES.get(role, []):
        new = re.sub(pattern, replacement, upgraded, count=1)
        if new != upgraded:
            return new

    for pattern, replacement in GENERAL_BULLET_UPGRADES:
        new = re.sub(pattern, replacement, upgraded, count=1)
        if new != upgraded:
            return new

    weak_starts = ["i ", "my ", "the ", "a ", "an ", "also ", "then "]
    line_lower = upgraded.lower().strip()
    for w in weak_starts:
        if line_lower.startswith(w):
            return f"Developed {upgraded.strip()[len(w):]}"

    return upgraded


def _generate_professional_summary(skills: List[str], role: str) -> str:
    top_skills = ", ".join(skills[:5]) if skills else "software development"
    template = ROLE_SUMMARIES.get(role, (
        "Experienced software professional with demonstrated expertise in {skills}. "
        "Proven track record of delivering high-quality solutions that drive business impact. "
        "Passionate about leveraging technology to solve complex problems."
    ))
    return template.format(skills=top_skills)


def _extract_name(text: str) -> str:
    """Try to extract a person's name from the first few lines of a resume."""
    for line in text.strip().splitlines()[:5]:
        stripped = line.strip()
        if not stripped or len(stripped) > 60:
            continue
        # Skip lines that look like section headings, emails, phones, or URLs
        if re.search(r"[@:/]|^\d|\b(skills|experience|education|summary|objective|contact)\b", stripped, re.I):
            continue
        # A name is typically 2-4 title-case words at the top
        words = stripped.split()
        if 1 <= len(words) <= 5 and all(w[0].isupper() for w in words if w.isalpha()):
            return stripped
    return ""


def _extract_contact(text: str) -> Dict[str, str]:
    """Extract email, phone, and location from resume text."""
    contact: Dict[str, str] = {}
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    if email:
        contact["email"] = email.group(0)
    phone = re.search(r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}", text)
    if phone:
        contact["phone"] = phone.group(0)
    # Look for city/state patterns
    loc = re.search(r"\b([A-Z][a-z]+(?:\s[A-Z][a-z]+)?),?\s*([A-Z]{2})\b", text)
    if loc:
        contact["location"] = f"{loc.group(1)}, {loc.group(2)}"
    return contact


def _extract_education(text: str) -> List[str]:
    """Extract education lines from resume text."""
    edu_lines = []
    text_lower = text.lower()
    in_edu = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            if in_edu:
                in_edu = False
            continue
        if re.search(r"\b(education|academic|degree|university|college)\b", stripped, re.I):
            in_edu = True
            if len(stripped) > 20:  # It's a content line, not just a heading
                edu_lines.append(stripped)
            continue
        if in_edu and stripped:
            edu_lines.append(stripped)
    # Fallback: look for degree patterns anywhere
    if not edu_lines:
        for line in text.splitlines():
            if re.search(r"\b(B\.?S\.?|B\.?A\.?|M\.?S\.?|M\.?A\.?|Ph\.?D|Bachelor|Master|MBA)\b", line):
                edu_lines.append(line.strip())
    return edu_lines[:4]


def regenerate_resume(resume_text: str, job_description: str, detected_role: str = None) -> RegenerateResponse:
    """Regenerate resume as a clean, human-written professional document."""
    logger.info("Running resume regeneration")

    resume_skills = _extract_skills(resume_text)
    jd_skills = _extract_skills(job_description)
    all_skills = sorted(set(resume_skills) | (set(jd_skills) & set(resume_skills)))
    missing = sorted(set(jd_skills) - set(resume_skills))

    role = detected_role or _detect_role(resume_skills)
    improvements = []

    # Extract structured info from original resume
    name = _extract_name(resume_text)
    contact = _extract_contact(resume_text)
    education = _extract_education(resume_text)

    # Upgrade bullet points
    lines = resume_text.strip().splitlines()
    upgraded_bullets = []
    bullets_upgraded = 0

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        # Skip lines that are contact info, names, or section headings
        if re.search(r"[@:/]|^\+?\(?\d", stripped):
            continue
        if re.search(r"^\b(skills|experience|education|summary|objective|contact|projects|certifications)\b\s*:?\s*$", stripped, re.I):
            continue
        if stripped == name:
            continue
        # Skip short "label: value" skill listings
        if re.match(r"^(Skills|Technologies|Tech Stack)\s*:", stripped, re.I):
            continue

        enhanced = _upgrade_bullet(stripped, role)
        if enhanced != stripped:
            bullets_upgraded += 1
        # Only include meaningful content lines
        if len(enhanced) > 10:
            upgraded_bullets.append(enhanced)

    if bullets_upgraded > 0:
        improvements.append(f"Strengthened {bullets_upgraded} bullet points with action verbs and measurable impact")

    # ── Build clean, human-like resume ───────────────────────────
    out = []

    # Name
    if name:
        out.append(name.upper())
    else:
        out.append("[YOUR NAME]")
    out.append("")

    # Contact line
    contact_parts = []
    if contact.get("email"):
        contact_parts.append(contact["email"])
    if contact.get("phone"):
        contact_parts.append(contact["phone"])
    if contact.get("location"):
        contact_parts.append(contact["location"])
    if contact_parts:
        out.append("  |  ".join(contact_parts))
    else:
        out.append("[email]  |  [phone]  |  [location]")
    out.append("")

    # Professional Summary
    out.append("PROFESSIONAL SUMMARY")
    out.append("")
    out.append(_generate_professional_summary(resume_skills, role))
    out.append("")
    improvements.append("Added a tailored professional summary")

    # Skills
    out.append("SKILLS")
    out.append("")
    # Combine resume skills + top missing JD skills
    combined_skills = list(resume_skills)
    for s in missing[:3]:
        if s not in combined_skills:
            combined_skills.append(s)
    # Format as rows of 4-5
    for i in range(0, len(combined_skills), 5):
        chunk = combined_skills[i:i+5]
        out.append("  " + "  |  ".join(chunk))
    out.append("")
    if missing:
        improvements.append(f"Incorporated {min(len(missing), 3)} in-demand skills from the job description")

    # Experience
    out.append("EXPERIENCE")
    out.append("")
    for bullet in upgraded_bullets:
        out.append(f"  - {bullet}")
    out.append("")
    improvements.append("Formatted experience with clean bullet points")

    # Education
    if education:
        out.append("EDUCATION")
        out.append("")
        for edu_line in education:
            # Clean up bullet markers
            clean = re.sub(r"^[\-\*\+]\s*", "", edu_line)
            out.append(f"  {clean}")
        out.append("")
        improvements.append("Preserved and formatted education section")

    resume_output = "\n".join(out)
    improvements.append("Structured with standard resume sections for ATS compatibility")

    return RegenerateResponse(
        regenerated_resume=resume_output,
        detected_role=role,
        improvements_made=improvements,
    )


# =====================================================================
#  Core helpers
# =====================================================================

def _extract_skills(text: str) -> List[str]:
    text_lower = text.lower()
    found: Set[str] = set()
    for keyword, canonical in SKILL_CATALOG.items():
        if re.search(rf"\b{re.escape(keyword)}\b", text_lower):
            found.add(canonical)
    return sorted(found)


def _check_ats_sections(resume_text: str) -> Tuple[int, List[str]]:
    text_lower = resume_text.lower()
    found = sum(1 for s in ATS_SECTIONS if s in text_lower)
    total = len(ATS_SECTIONS)
    score = min(100, int((found / total) * 100))
    issues: List[str] = []
    if found < 4:
        issues.append("Missing standard sections — add Summary, Experience, Education, and Skills headings")
    if "contact" not in text_lower and "email" not in text_lower and "phone" not in text_lower:
        issues.append("No clear contact information section detected")
    if len(resume_text) < 300:
        issues.append("Resume appears very short — aim for at least one full page")
    return score, issues


def _deterministic_jitter(text: str, base: int, spread: int = 10) -> int:
    h = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
    offset = (h % (spread * 2 + 1)) - spread
    return max(0, min(100, base + offset))


# =====================================================================
#  Main analysis
# =====================================================================

def _mock_analyze_resume(resume_text: str, job_description: str) -> AnalysisResponse:
    logger.info("Running mock analysis (rule-based, no API call)")

    resume_skills = _extract_skills(resume_text)
    jd_skills = _extract_skills(job_description)

    matched = sorted(set(resume_skills) & set(jd_skills))
    missing = sorted(set(jd_skills) - set(resume_skills))
    extra = sorted(set(resume_skills) - set(jd_skills))

    total_jd = max(len(jd_skills), 1)
    match_pct = round(len(matched) / total_jd * 100, 1)

    detected_role = _detect_role(resume_skills)

    combined_text = resume_text + job_description
    section_score, ats_issues = _check_ats_sections(resume_text)
    keyword_score = _deterministic_jitter(combined_text, int(match_pct), 8)
    format_score = _deterministic_jitter(resume_text, 75, 12)
    ats_overall = int(keyword_score * 0.4 + format_score * 0.3 + section_score * 0.3)

    overall_match = int(match_pct * 0.5 + keyword_score * 0.25 + section_score * 0.25)
    overall_match = max(10, min(95, overall_match))

    keyword_suggestions = []
    for i, skill in enumerate(missing[:6]):
        importance = "high" if i < 2 else ("medium" if i < 4 else "low")
        keyword_suggestions.append(KeywordSuggestion(
            keyword=skill, importance=importance,
            context=f"Add '{skill}' to your Skills section and mention it in experience bullets",
        ))

    recommendations = []
    if missing:
        recommendations.append(Recommendation(
            category="keywords", priority="high",
            suggestion=f"Add these missing skills: {', '.join(missing[:4])}",
            example=f"Skills: {', '.join(matched[:3] + missing[:2])}" if matched else None,
        ))
    if format_score < 80:
        recommendations.append(Recommendation(
            category="format", priority="medium",
            suggestion="Use clear section headings (Summary, Experience, Education, Skills) for better ATS parsing",
            example="Instead of 'What I've Done', use 'Professional Experience'",
        ))
    if len(resume_text.split()) < 200:
        recommendations.append(Recommendation(
            category="content", priority="high",
            suggestion="Expand your resume — quantify achievements and add context to each role",
            example="Instead of 'Built API', write 'Designed REST API serving 10K+ daily requests'",
        ))
    recommendations.append(Recommendation(
        category="content", priority="medium",
        suggestion="Quantify achievements wherever possible to demonstrate measurable impact",
        example="'Reduced page load time by 40%' instead of 'Improved performance'",
    ))
    if extra:
        recommendations.append(Recommendation(
            category="content", priority="low",
            suggestion=f"Your extra skills ({', '.join(extra[:3])}) are valuable — tailor them to this role",
            example=None,
        ))

    strengths = []
    if len(matched) >= 3:
        strengths.append(f"Strong skill alignment — {len(matched)} skills match the job requirements")
    if matched:
        strengths.append(f"Relevant technical expertise in {', '.join(matched[:3])}")
    if extra:
        strengths.append(f"Additional skills like {', '.join(extra[:2])} add breadth beyond the role")
    if section_score >= 60:
        strengths.append("Well-structured resume with ATS-friendly sections")
    if len(resume_text.split()) > 300:
        strengths.append("Substantial detail about experience and qualifications")
    if not strengths:
        strengths.append("Resume provides a foundation to build upon for this role")

    if match_pct >= 70:
        summary = (
            f"Strong candidate for {detected_role} with {len(matched)} of {total_jd} required skills. "
            f"The resume demonstrates solid alignment. "
            + (f"Focus on adding {', '.join(missing[:2])} to strengthen the application." if missing else
               "Consider emphasizing quantifiable achievements to stand out further.")
        )
    elif match_pct >= 40:
        summary = (
            f"Moderate match for {detected_role} with {len(matched)} of {total_jd} required skills. "
            f"Key gaps: {', '.join(missing[:3])}. Addressing these would significantly improve competitiveness."
        )
    else:
        summary = (
            f"Limited overlap for {detected_role} — {len(matched)} of {total_jd} required skills found. "
            f"Needs tailoring, particularly: {', '.join(missing[:3])}."
        )

    return AnalysisResponse(
        overall_match_score=overall_match,
        summary=summary,
        detected_role=detected_role,
        skill_gap=SkillGap(matched_skills=matched, missing_skills=missing,
                           extra_skills=extra, match_percentage=match_pct),
        ats_score=ATSScore(overall_score=ats_overall, format_score=format_score,
                           keyword_score=keyword_score, section_score=section_score,
                           issues=ats_issues or ["No major issues detected"]),
        keyword_suggestions=keyword_suggestions,
        recommendations=recommendations,
        strengths=strengths,
    )


# =====================================================================
#  Public entry point — Gemini first, mock fallback
# =====================================================================

def analyze_resume(resume_text: str, job_description: str) -> AnalysisResponse:
    """
    Analyze a resume against a job description.

    Strategy:
      1. If GEMINI_API_KEY is present → try Gemini AI analysis.
      2. If Gemini fails (any reason) → log the error and fall back to mock.
      3. If GEMINI_API_KEY is absent → use mock directly (no network call).
    """
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()

    if gemini_key:
        try:
            from app.services.gemini_service import analyze_with_gemini
            logger.info("GEMINI_API_KEY detected — attempting Gemini analysis")
            return analyze_with_gemini(resume_text, job_description)
        except Exception as exc:
            logger.warning(
                "Gemini analysis failed (%s: %s) — falling back to mock analysis",
                type(exc).__name__, exc,
            )

    logger.info("Using rule-based mock analysis")
    return _mock_analyze_resume(resume_text, job_description)
