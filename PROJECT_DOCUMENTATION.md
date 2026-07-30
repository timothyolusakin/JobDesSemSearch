# JobDesSemSearch - Comprehensive Project Documentation

## 1. Project Overview

**JobDesSemSearch** is a Domain-Driven Natural Language Processing (NLP) and Semantic Search application designed to evaluate how well a candidate's CV/Resume aligns with a Job Description (JD). 

Unlike traditional keyword-only search systems, **JobDesSemSearch** leverages a hybrid matching engine:
1. **Dynamic, Versioned Taxonomy System**: Stored in PostgreSQL with an append-only event sourcing version model.
2. **Sentence-Level SBERT Semantic Embedding**: Uses `sentence-transformers` (`all-MiniLM-L6-v2`) to capture context, achievements, and implicit semantic alignment.
3. **Candidate Strength Profiling**: Chunks text at the sentence level to extract top candidate strengths accompanied by **direct CV evidence quotes** and matched job requirements.
4. **Privacy-Preserving Analytics**: Tracks total visits and match evaluations with SHA-256 IP anonymization.

---

## 2. Architecture & Layering (Domain-Driven Design)

The project strictly follows **Domain-Driven Design (DDD)** principles to decouple core business logic from frameworks, UI, and external technical capabilities.

```
JobDesSemSearch/
├── domain/                      # LAYER 1: Core Domain Entities & Business Rules
│   ├── models.py                # Value objects (MatchResult, TaxonomyAggregate, TaxonomyEvent, VisitorMetrics, etc.)
│   └── taxonomies.py            # ITaxonomyRepository interface & BaseTaxonomy dynamic wrapper
│
├── application/                 # LAYER 2: Application Use Cases & Orchestration Services
│   ├── matcher_service.py       # CVJobMatcherService orchestration
│   ├── strength_service.py      # CandidateStrengthAnalyzer use case
│   ├── taxonomy_service.py      # TaxonomyApplicationService (Create, Edit, Read, Rollback)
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
│       │   ├── index.html       # HTML5 Jinja2 SSR template
│       │   └── taxonomy_admin.html # Web UI for editing taxonomies & version history timeline
│       └── static/
│           └── style.css        # Vanilla CSS design system (Dark mode & glassmorphism)
│
├── tests/                       # Automated Unit Test Suite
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

## 3. Dynamic Versioned Taxonomy Architecture

### 3.1. Append-Only Event Sourcing Schema
```sql
CREATE TABLE IF NOT EXISTS taxonomy_versions (
    id SERIAL PRIMARY KEY,
    version INT NOT NULL UNIQUE,
    action_type VARCHAR(50) NOT NULL,      -- 'ADDED', 'EDITED', 'ROLLBACK'
    target_taxonomy VARCHAR(255) NOT NULL, -- Name of affected taxonomy or 'ALL'
    data JSONB NOT NULL,                   -- Complete aggregate JSON snapshot
    updated_by VARCHAR(255) NOT NULL DEFAULT 'system',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

### 3.2. Key Versioning Rules
- **No Deletion Permitted (Audit Policy)**: Taxonomies cannot be hard-deleted. Only `ADDED`, `EDITED`, and `ROLLBACK` actions exist.
- **Automatic Default Seeding**: If the database table is empty, Version 1 is automatically seeded with default data (*Data Engineering*, *Data Science*, *Analytics Engineering*).
- **Instant Version Rollbacks**: Restoring a historical version appends a new snapshot version (`version = max_version + 1`) with `action_type = 'ROLLBACK'`.

---

## 4. Execution & Testing Guide

### Running Web Application & PostgreSQL (Docker)
```bash
docker compose up --build
```
> Open matcher: **`http://localhost:8285`**  
> Open taxonomy admin: **`http://localhost:8285/taxonomies/admin`**

### Running Web Application (Local Python Fallback)
```bash
python app.py
```

### Running Automated Test Suite
```bash
python3 -m unittest discover -s tests
```
