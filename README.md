<div align="center">

# Resumify

### Smart resumes. Smarter careers.

**AI-powered resume analyzer and career assistant — built with FastAPI + Google Gemini**

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Gemini](https://img.shields.io/badge/Google_Gemini-1.5_Flash-4285F4?style=flat-square&logo=google&logoColor=white)](https://ai.google.dev)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

[Features](#-features) · [Demo](#-demo) · [Tech Stack](#-tech-stack) · [Getting Started](#-getting-started) · [API Docs](#-api-reference) · [Project Structure](#-project-structure)

</div>

---

## Overview

**Resumify** is a full-stack web application that analyzes your resume against any job description and gives you actionable, AI-powered feedback — instantly.

Upload your resume, paste a job description, and get:
- A detailed **ATS compatibility score**
- A **skill gap breakdown** (matched, missing, and extra skills)
- **Role detection** — identifies your best-fit job title automatically
- **Smart recommendations** tailored to the detected role
- A fully **regenerated resume** optimized for the target role
- One-click **PDF export** of the improved resume

---

## Features

| Feature | Description |
|---|---|
| **Resume Upload** | Drag-and-drop or paste — supports PDF and DOCX |
| **AI Analysis** | Google Gemini 1.5 Flash analyzes resume vs. job description |
| **ATS Scoring** | Format, keyword, and section scores with issue detection |
| **Skill Gap Analysis** | Color-coded matched, missing, and extra skills |
| **Smart Role Detection** | 7-role fingerprint engine identifies your best-fit title |
| **Keyword Suggestions** | Prioritized list of high-impact missing keywords |
| **Recommendations** | Role-specific, actionable improvement cards |
| **Resume Regeneration** | Rewrites bullet points with action verbs and metrics |
| **PDF Export** | Download the regenerated resume as a professional PDF |
| **Fallback Mode** | Rule-based mock analysis if Gemini is unavailable |
| **Responsive UI** | Sidebar layout with full mobile support |

---

## Demo

```
1. Upload your resume (PDF or DOCX) or paste plain text
2. Paste the target job description
3. Click "Analyze Match"
4. Review scores, skill gaps, ATS details, and recommendations
5. Click "Yes, Regenerate" to get an optimized resume
6. Download as PDF or TXT
```

> **Live at:** `http://localhost:8000` after running locally

---

## Tech Stack

### Backend
| Package | Version | Purpose |
|---|---|---|
| **FastAPI** | 0.115 | REST API framework |
| **Uvicorn** | 0.30 | ASGI server |
| **Google Generative AI** | ≥0.8 | Gemini AI analysis |
| **pdfplumber** | 0.11 | PDF text extraction |
| **python-docx** | 1.1 | DOCX text extraction |
| **ReportLab** | ≥4.0 | PDF generation |
| **Pydantic** | 2.9 | Data validation & schemas |
| **Jinja2** | 3.1 | HTML templating |

### Frontend
| Technology | Purpose |
|---|---|
| **Vanilla JavaScript** | State management, API calls, DOM rendering |
| **Custom CSS** | Full design system with CSS variables |
| **SVG Animations** | Animated score circles |
| **Inter (Google Fonts)** | Typography |

---

## Project Structure

```
resumify/
├── app/
│   ├── api/
│   │   ├── routes_analyze.py     # /analyze, /regenerate, /download-pdf
│   │   ├── routes_upload.py      # /upload-resume
│   │   └── routes_health.py      # /health
│   ├── models/
│   │   └── schemas.py            # Pydantic request/response models
│   ├── services/
│   │   ├── gemini_service.py     # Google Gemini AI integration
│   │   ├── analysis_service.py   # Rule-based mock + wrapper logic
│   │   ├── parser_service.py     # PDF & DOCX text extraction
│   │   └── pdf_service.py        # ReportLab PDF generation
│   ├── utils/
│   │   ├── validators.py         # File upload validation
│   │   └── text_cleaning.py      # Text normalization
│   ├── prompts/
│   │   └── job_matching.py       # Prompt templates
│   ├── config.py                 # Settings & .env loader
│   └── main.py                   # FastAPI app factory
├── static/
│   ├── css/style.css             # Complete design system (1600+ lines)
│   └── js/app.js                 # Frontend logic (vanilla JS)
├── templates/
│   └── index.html                # Single-page app template
├── uploads/                      # Temporary file storage (gitignored)
├── .env.example                  # Environment variable template
├── requirements.txt
└── run.py                        # Entry point
```

---

## Getting Started

### Prerequisites
- Python 3.9+
- A [Google Gemini API key](https://aistudio.google.com/app/apikey) *(free)*

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/ShamnaNS/resumify.git
cd resumify

# 2. Install dependencies
pip3 install -r requirements.txt

# 3. Set up environment variables
cp .env.example .env
```

### Configure `.env`

Open `.env` and add your keys:

```env
GEMINI_API_KEY=your_gemini_api_key_here     # Required for AI analysis
ANTHROPIC_API_KEY=                           # Optional (unused currently)
CLAUDE_MODEL=claude-sonnet-4-20250514
MAX_FILE_SIZE_MB=10
```

> **Get a free Gemini key →** [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

### Run

```bash
python3 run.py
```

Visit **[http://localhost:8000](http://localhost:8000)**

Swagger API docs available at **[http://localhost:8000/docs](http://localhost:8000/docs)**

---

## API Reference

### `POST /api/upload-resume`
Upload a PDF or DOCX resume file.

**Request:** `multipart/form-data` with `file` field

**Response:**
```json
{
  "file_id": "uuid-string",
  "filename": "resume.pdf",
  "text_preview": "First 500 characters...",
  "word_count": 342
}
```

---

### `POST /api/analyze`
Analyze resume against a job description.

**Request:**
```json
{
  "resume_text": "Your resume content...",
  "job_description": "Job posting content...",
  "file_id": "optional-uuid"
}
```

**Response:**
```json
{
  "overall_match_score": 78,
  "summary": "Strong candidate for Backend Developer...",
  "detected_role": "Backend Developer",
  "skill_gap": {
    "matched_skills": ["Python", "FastAPI", "Docker"],
    "missing_skills": ["Kubernetes", "AWS"],
    "extra_skills": ["Vue.js"],
    "match_percentage": 72.5
  },
  "ats_score": {
    "overall_score": 81,
    "format_score": 85,
    "keyword_score": 79,
    "section_score": 76,
    "issues": ["Missing certifications section"]
  },
  "keyword_suggestions": [...],
  "recommendations": [...],
  "strengths": [...]
}
```

---

### `POST /api/regenerate`
Regenerate and optimize the resume for the detected role.

**Request:**
```json
{
  "resume_text": "Original resume...",
  "job_description": "Job posting...",
  "detected_role": "Backend Developer"
}
```

**Response:**
```json
{
  "regenerated_resume": "JOHN DOE\n\nPROFESSIONAL SUMMARY\n...",
  "detected_role": "Backend Developer",
  "improvements_made": [
    "Strengthened 5 bullet points with action verbs and measurable impact",
    "Added a tailored professional summary",
    "Incorporated 3 in-demand skills from the job description"
  ]
}
```

---

### `POST /api/download-pdf`
Generate and download the resume as a formatted PDF.

**Request:** Same as `/api/regenerate`

**Response:** `application/pdf` binary file

---

### `GET /api/health`
```json
{ "status": "ok" }
```

---

## How the Analysis Works

```
Resume + Job Description
         │
         ▼
  GEMINI_API_KEY set?
    ├── YES → Gemini 1.5 Flash API call
    │          └── Parse structured JSON response
    │          └── On failure → fallback ↓
    └── NO  → Rule-based mock engine
                 ├── Skill extraction (100+ skill catalog)
                 ├── Role detection (7-role fingerprint system)
                 ├── ATS scoring (format + keyword + section)
                 └── Deterministic recommendations
         │
         ▼
  AnalysisResponse (Pydantic)
         │
         ▼
  Frontend renders scores,
  chips, bars, suggestions
```

---

## Role Detection

The rule-based engine detects 7 roles using weighted fingerprints + combo bonuses:

| Role | Key Signals |
|---|---|
| Data Scientist | Python, Pandas, ML, Data Science, R |
| ML Engineer | TensorFlow, PyTorch, LLM, Generative AI |
| Frontend Developer | React, TypeScript, HTML, CSS, Vue.js |
| Backend Developer | FastAPI, Django, Spring Boot, REST APIs |
| Full Stack Developer | React + Node.js, Python + JavaScript |
| DevOps Engineer | Docker, Kubernetes, Terraform, CI/CD |
| Mobile Developer | Swift, Kotlin, React Native |

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GEMINI_API_KEY` | Recommended | *(empty)* | Google Gemini API key — enables AI analysis |
| `ANTHROPIC_API_KEY` | No | *(empty)* | Anthropic key (reserved for future use) |
| `CLAUDE_MODEL` | No | `claude-sonnet-4-20250514` | Claude model name |
| `MAX_FILE_SIZE_MB` | No | `10` | Max upload size in MB |
| `UPLOAD_DIR` | No | `uploads` | Temp directory for uploaded files |

---

## Contributing

Pull requests are welcome!

```bash
# Fork the repo, then:
git checkout -b feature/your-feature-name
git commit -m "Add: your feature description"
git push origin feature/your-feature-name
# Open a Pull Request
```

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## Author

**Shamna NS**  
[github.com/ShamnaNS](https://github.com/ShamnaNS)

---

<div align="center">
  <sub>Built with FastAPI · Powered by Google Gemini · Styled with ❤️</sub>
</div>
