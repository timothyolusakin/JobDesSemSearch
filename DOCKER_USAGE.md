# Running JobDesSemSearch

This document explains how to run the CV-Job Description Matcher in different modes.

## Local Execution

### Interactive CLI Mode (Recommended)
```bash
python cli.py
```
Launches the interactive CLI where you can:
- Select a taxonomy (DataScience or DataEngineering)
- Paste a CV
- Paste a job description
- View detailed matching results
- Run multiple matches in one session

### Batch Mode
```bash
python main.py
```
Runs a pre-configured match with hardcoded CV and job description. Useful for testing.

---

## Docker Execution

### Build the Docker Image
```bash
docker-compose up --build
```

### ⭐ Run Interactive CLI Mode (Recommended)
```bash
docker-compose run --rm job-des-sem-search python cli.py
```
This launches the interactive CLI inside the container where you can:
- Select a taxonomy
- Paste CVs and job descriptions
- View detailed results
- Run multiple matches

### Run Batch Mode
```bash
docker-compose run --rm job-des-sem-search python main.py
```
Runs the batch mode (main.py) with pre-configured CV and job description.

### Open Shell in Container
```bash
docker-compose run --rm job-des-sem-search bash
```
Opens an interactive bash shell to run commands directly in the container.

---

## Docker Compose Quick Commands

| Command | Description |
|---------|-------------|
| `docker-compose build` | Build Docker image |
| `docker-compose run --rm job-des-sem-search python cli.py` | Run interactive CLI ⭐ |
| `docker-compose run --rm job-des-sem-search python main.py` | Run batch mode |
| `docker-compose run --rm job-des-sem-search bash` | Open shell |
| `docker-compose down` | Remove containers and networks |

**Note:** Use `docker-compose run --rm` for interactive commands. The `--rm` flag automatically removes the container after it exits.

---

## Available Taxonomies

### 1. DataScience
For Data Science roles with categories:
- Machine Learning: Scikit-Learn, XGBoost, Random Forest, Regression
- Deep Learning: PyTorch, TensorFlow, Keras, Transformers
- Analytics & Math: Python, Pandas, NumPy, Statistics, Hypothesis Testing
- Deployment: MLflow, FastAPI, Docker, ONNX

### 2. DataEngineering
For Data Engineering roles with categories:
- Orchestration: Airflow, Dagster, Prefect
- Transformation & Modeling: dbt, SQL, Data Modeling, Star Schema
- Data Warehousing: Snowflake, BigQuery, Redshift, Databricks
- Cloud & Infrastructure: AWS, GCP, Terraform, Docker

---

## Understanding the Output

The matching results show:

1. **Overall Match Score**: Combined score from semantic and skill matching
2. **Semantic Alignment**: How similar the CV and job description are in meaning
3. **Skill Coverage**: What percentage of required skills are present in the CV
4. **Category Breakdown**: 
   - ✓ Matched Skills: Skills present in both CV and JD
   - ✗ Missing Skills: Required skills not found in CV

---

## Troubleshooting

### Docker daemon not running
On macOS, start Docker Desktop:
```bash
open /Applications/Docker.app
```

### ModuleNotFoundError
Rebuild the Docker image:
```bash
docker-compose up --build
```

### Port already in use
Change the working directory or stop other containers:
```bash
docker ps
docker stop <container-id>
```

---

## Requirements

- Python 3.11+
- Docker & Docker Compose
- 4GB+ RAM (for ML models)
- Internet connection (for first-time downloads)

See `requirements.txt` for Python dependencies.
