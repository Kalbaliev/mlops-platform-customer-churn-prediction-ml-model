# MLOps Churn Prediction Serving API

Production FastAPI service for customer churn prediction: XGBoost inference, SHAP explainability, LLM (Gemini) insights, drift detection, JWT auth, and PostgreSQL storage.

**Stack:** FastAPI, MLflow, MinIO, PostgreSQL, Google Gemini, Jenkins, Gitea.

---

## Quick Start (Serving Only)

```bash
cd mlops-serving
./setup_venv.sh
# Create .env (MLFLOW_TRACKING_URI, MLFLOW_S3_*, GOOGLE_API_KEY, JWT_SECRET) and config/config.yaml (DB)
./run.sh
```

MLOps Platform UI: <http://localhost:3002


---

## Full Pipeline Startup Guide

End-to-end setup (infra → Gitea → Jenkins → training → deploy):

| Step | Action |
|------|--------|
| 1 | **mlops-infra:** Run `setup.sh` |
| 2 | **mlops-infra:** `scripts/create-gitea-users.sh` |
| 3 | **mlops-infra:** `scripts/ssh-setup.sh` |
| 4 | **mlops-infra:** `scripts/get_ssh_key.sh` — copy Jenkins SSH key for credentials |
| 5 | Get **Jenkins token** and log in |
| 6 | Install Jenkins plugins: **SSH Agent**, **Gitea** |
| 7 | Add Jenkins credentials: **SSH key** + **Gitea user** |
| 8 | Configure **Gitea ↔ Jenkins** connection (webhook/repo link) |
| 9 | **mlops-training:** Run `scripts/training-setup.sh` |
| 10 | **mlops-training:** Run `run_training.sh` |
| 11 | Push **mlops-serving** (and training) projects to **Gitea** |
| 12 | **Deploy to Kubernetes** via Jenkins CI/CD pipeline |

---

## API Overview

- **Inference:** `POST /api/v1/inference/single`, `POST /api/v1/inference/batch`
- **Explainability:** `POST /api/v1/explainability/humanize` (JWT)
- **Monitoring:** `POST /api/v1/monitoring/drift/check`, `GET /api/v1/monitoring/health`
- **Auth:** `POST /auth/register`, `POST /auth/login` — use Bearer token for protected routes.
