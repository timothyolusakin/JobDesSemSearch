# JobDesSemSearch - Comprehensive Project Documentation

## 1. Project Overview

**JobDesSemSearch** is a Domain-Driven Natural Language Processing (NLP) and Semantic Search application designed to evaluate how well a candidate's CV/Resume aligns with a Job Description (JD). 

Unlike traditional keyword-only search systems, **JobDesSemSearch** leverages a hybrid matching engine:
1. **Domain-Driven Skill Taxonomies**: Identifies exact domain skills across predefined role taxonomies (*Data Engineering*, *Data Science*, *Analytics Engineering*).
2. **Sentence-Level SBERT Semantic Embedding**: Uses `sentence-transformers` (`all-MiniLM-L6-v2`) to capture context, achievements, and implicit semantic alignment.
3. **Candidate Strength Profiling**: Chunks text at the sentence level to extract top candidate strengths accompanied by **direct CV evidence quotes** and matched job requirements.
4. **Privacy-Preserving Analytics**: Tracks total visits and match evaluations with SHA-256 IP anonymization.

---

## 2. Architecture & Layering (Domain-Driven Design)

The project strictly follows **Domain-Driven Design (DDD)** principles to decouple core business logic from frameworks, UI, and external technical capabilities.

```
JobDesSemSearch/
├── domain/                      # LAYER 1: Core Domain Entities & Business Rules
│   ├── models.py                # Value objects (MatchResult, CandidateStrengthProfile, VisitorMetrics, etc.)
│   └── taxonomies.py            # Predefined domain skill taxonomies (Data Science, Data Engineering, etc.)
│
├── application/                 # LAYER 2: Application Use Cases & Orchestration Services
│   ├── matcher_service.py       # CVJobMatcherService orchestration
│   ├── strength_service.py      # CandidateStrengthAnalyzer use case
│   └── analytics_service.py     # Analytics & visitor tracking use case
│
├── infrastructure/              # LAYER 3: External Adapters & Technical Infrastructure
│   ├── semantic.py              # SentenceTransformers (SBERT) embedding adapter
│   ├── extractor.py             # spaCy NER skill extractor
│   ├── chunker.py               # NLP sentence & bullet text chunker
│   └── analytics_repository.py  # Thread-safe persistent file store for analytics (data/analytics.json)
│
├── interfaces/                  # LAYER 4: Presentation Adapters (Decoupled UI)
│   └── web/                     # Web Presentation Interface (Flask SSR)
│       ├── controllers.py       # Web HTTP route handlers & DTO mappers
│       ├── app.py               # Flask application factory
│       ├── templates/
│       │   └── index.html       # HTML5 Jinja2 SSR template
│       └── static/
│           └── style.css        # Vanilla CSS design system (Dark mode & glassmorphism)
│
├── tests/                       # Automated Unit Test Suite
│   ├── test_strength_service.py # Unit tests for chunking & strength profiling
│   └── test_web_interface.py    # Unit tests for web controllers & analytics
│
├── app.py                       # Root launcher for web application
├── cli.py                       # Interactive CLI interface
├── main.py                      # Batch demo script
├── Dockerfile                   # PyTorch CPU & spaCy container definition
└── docker-compose.yml           # Docker orchestration configuration (Port 8285)
```

---

## 3. Features Implemented

### 3.1. Hybrid CV-JD Matcher
- **Semantic Score**: Computes cosine similarity between sentence embeddings of CV and JD texts.
- **Skill Score**: Computes category-by-category skill coverage using spaCy NER matching against selected role taxonomies.
- **Weighted Overall Score**: Allows configurable weighting (default 60% semantic / 40% skill) to compute the final match percentage.

### 3.2. Chunk-Level Candidate Strength & Archetype Profiling
- **Sentence Chunking**: Splits CV and JD into logical bullet points and sentences.
- **Similarity Matrix**: Generates a 2D cosine similarity matrix between all CV chunks and JD chunks.
- **Direct Evidence Quote Extraction**: Highlights the candidate's top strengths alongside:
  - **Primary Role Archetype** (e.g., *DataEngineering Specialist*).
  - Exact **CV Evidence Quote** proving the accomplishment.
  - Matched **Job Requirement Quote** from the JD.
  - **Value-Add Bonus Skills** (skills in CV that exceed JD requirements).

### 3.3. Web Interface (Server-Side Rendered)
- Built with **Flask**, **HTML5**, and **Vanilla CSS** (zero heavy JavaScript frameworks).
- **Dark Mode Aesthetic**: Custom Indigo/Emerald palette with glassmorphic header and cards.
- **Interactive Controls**: Taxonomy dropdown, semantic weight slider, dual textareas.
- **Visual Dashboards**: Score progress bars, archetype badges, strength quote callouts, and skill category tags.

### 3.4. Privacy-Preserving Analytics Tracking
- Tracks total page views (`Visits`) and evaluations run (`Matches`).
- **IP Anonymization**: Client IP addresses are hashed using SHA-256 with a secret salt (`hashlib.sha256(f"salt_{ip}")`) before saving. No plain IP addresses are written to disk.
- Header metrics counter badge rendered directly on the home page.

---

## 4. File Guide & Responsibilities

| File Path | Role & Purpose |
| :--- | :--- |
| `domain/models.py` | Data structures: `MatchResult`, `CategoryReport`, `CandidateStrength`, `CandidateStrengthProfile`, `VisitorMetrics`. |
| `domain/taxonomies.py` | Taxonomies for Data Science, Data Engineering, and Analytics Engineering. |
| `application/matcher_service.py` | Orchestrates skill extraction, semantic matching, and strength evaluation. |
| `application/strength_service.py` | Analyzes chunk similarity matrices to extract top strengths & evidence quotes. |
| `application/analytics_service.py` | Orchestrates page visit logging and evaluation metrics increments. |
| `infrastructure/semantic.py` | Wraps Hugging Face SBERT (`all-MiniLM-L6-v2`) for batch sentence encoding. |
| `infrastructure/extractor.py` | Wraps spaCy (`en_core_web_sm`) for skill phrase extraction. |
| `infrastructure/chunker.py` | Utility for breaking raw CV/JD text into clean sentence & bullet chunks. |
| `infrastructure/analytics_repository.py` | Thread-safe, persistent JSON file store for visitor analytics. |
| `interfaces/web/controllers.py` | Handles HTTP GET `/` and POST `/match`, hashes client IPs, maps DTOs to view models. |
| `interfaces/web/app.py` | Flask application factory. |
| `interfaces/web/templates/index.html` | Semantic Jinja2 template for input forms, score cards, and strength profiles. |
| `interfaces/web/static/style.css` | Vanilla CSS styling for dark mode glassmorphism UI. |
| `app.py` | Root web server entry point (Port 8285). |
| `cli.py` | Interactive command-line interface. |
| `docker-compose.yml` | Container configuration mapping port `8285:8285`. |

---

## 5. Execution Guide

### Running Web Application (Docker - Recommended)
```bash
docker compose up --build
```
> Open browser at: **`http://localhost:8285`**

### Running Web Application (Local Python)
```bash
python app.py
```
> Open browser at: **`http://localhost:8285`**

### Running Interactive CLI
```bash
docker compose run --rm job-des-sem-search python cli.py
```

### Running Automated Test Suite
```bash
python3 -m unittest discover -s tests
```
