# JobDesSemSearch - Comprehensive Project Documentation

## 1. Project Overview

**JobDesSemSearch** is a Domain-Driven Natural Language Processing (NLP) and Semantic Search application designed to evaluate how well a candidate's CV/Resume aligns with a Job Description (JD). 

Unlike traditional keyword-only search systems, **JobDesSemSearch** leverages a hybrid matching engine:
1. **Dynamic, Versioned Taxonomy System**: Stored in PostgreSQL with an append-only event sourcing version model.
2. **Skill Gap Learning Path Engine**: Generates personalized remediation plans with curated course, documentation, and certification recommendations for missing skills.
3. **Sentence-Level SBERT Semantic Embedding**: Uses `sentence-transformers` (`all-MiniLM-L6-v2`) to capture context, achievements, and implicit semantic alignment.
4. **Candidate Strength Profiling**: Chunks text at the sentence level to extract top candidate strengths accompanied by **direct CV evidence quotes** and matched job requirements.
5. **Privacy-Preserving Analytics**: Tracks total visits and match evaluations with SHA-256 IP anonymization.

---

## 2. Architecture & Layering (Domain-Driven Design)

The project strictly follows **Domain-Driven Design (DDD)** principles to decouple core business logic from frameworks, UI, and external technical capabilities.

```
JobDesSemSearch/
├── domain/                      # LAYER 1: Core Domain Entities & Business Rules
│   ├── models.py                # Value objects (MatchResult, LearningResource, SkillGapRemediationPlan, etc.)
│   └── taxonomies.py            # ITaxonomyRepository interface & BaseTaxonomy dynamic wrapper
│
├── application/                 # LAYER 2: Application Use Cases & Orchestration Services
│   ├── matcher_service.py       # CVJobMatcherService orchestration
│   ├── strength_service.py      # CandidateStrengthAnalyzer use case
│   ├── taxonomy_service.py      # TaxonomyApplicationService (Create, Edit, Read, Rollback)
│   ├── learning_path_service.py # LearningPathApplicationService (Skill Gap Remediation Plan use case)
│   └── analytics_service.py     # Analytics & visitor tracking use case
│
├── infrastructure/              # LAYER 3: External Adapters & Technical Infrastructure
│   ├── postgres_taxonomy_repository.py # PostgreSQL taxonomy version repository (with local JSON fallback)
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
│       │   ├── index.html       # HTML5 Jinja2 SSR template with Learning Path Dashboard
│       │   └── taxonomy_admin.html # Web UI for editing taxonomies & version history timeline
│       └── static/
│           └── style.css        # Vanilla CSS design system (Dark mode & glassmorphism)
│
├── tests/                       # Automated Unit Test Suite
│   ├── test_learning_path_service.py # Unit tests for Skill Gap Learning Path & Rollback Atomic Behavior
│   ├── test_postgres_taxonomy_repository.py # Unit tests for versioned taxonomy event sourcing
│   ├── test_strength_service.py # Unit tests for chunking & strength profiling
│   └── test_web_interface.py    # Unit tests for web controllers & analytics
│
├── app.py                       # Root launcher for web application (Port 8285)
├── cli.py                       # Interactive CLI interface
├── main.py                      # Batch demo script
├── Dockerfile                   # PyTorch CPU & spaCy container definition
└── docker-compose.yml           # Docker orchestration configuration (PostgreSQL + Flask Web)
```

---

## 3. Atomic Versioned Learning Path Integration

Because learning resources are embedded inside `taxonomy_versions.data` JSONB snapshots, adding or modifying resources in a taxonomy creates a new immutable version. 

Restoring a previous version via `rollback_to_version` automatically restores the exact historical state of learning resources for all skills.

---

## 4. Execution & Testing Guide

### Running Web Application & PostgreSQL (Docker)
```bash
docker compose up --build
```
> Open matcher: **`http://localhost:8285`**  
> Open taxonomy admin: **`http://localhost:8285/taxonomies/admin`**

### Running Automated Test Suite
```bash
python3 -m unittest discover -s tests
```
