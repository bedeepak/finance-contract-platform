# Finance Contract Clause Extraction & Risk Analysis Platform

An AI-powered platform to upload, analyze, and review financial contracts. Extracts legal clauses, scores risk, performs gap analysis, and generates DOCX reports.

---

## 🚀 Quick Start (Docker)

### Prerequisites
- Docker & Docker Compose installed
- 4 GB RAM minimum

### 1. Clone and Configure

```bash
# Copy environment template
cp .env.example .env

# (Optional) Edit .env to add AI provider keys
# AI_PROVIDER=mock  ← works out of the box with no API keys
```

### 2. Run

```bash
docker-compose up --build
```

Wait ~3 minutes for first-time build (downloads Python packages and spaCy model).

### 3. Open Browser

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/api/docs

---

## 📋 Sample Login Flow

1. Open http://localhost:3000
2. Click **Register** → fill in email + password
3. Check **server console logs** for OTP (if SMTP not configured):
   ```
   docker-compose logs backend | grep OTP
   ```
4. Enter the 6-digit OTP to verify your account
5. You're logged in!

### Default Test Flow
```
Register → Verify OTP → Dashboard → Upload PDF/DOCX 
→ Click "Analyze" → View Clauses → View Gap Analysis → Review → Export Report
```

---

## 🔑 Environment Variables

| Variable | Default | Description |
|---|---|---|
| `AI_PROVIDER` | `mock` | `mock`, `openai`, or `anthropic` |
| `OPENAI_API_KEY` | _(empty)_ | Required if `AI_PROVIDER=openai` |
| `ANTHROPIC_API_KEY` | _(empty)_ | Required if `AI_PROVIDER=anthropic` |
| `SMTP_HOST` | `smtp.gmail.com` | SMTP server for email |
| `SMTP_USER` | _(empty)_ | Email address for sending OTPs |
| `SMTP_PASSWORD` | _(empty)_ | Email password/app password |
| `SECRET_KEY` | _(default)_ | JWT secret — **change in production** |
| `POSTGRES_PASSWORD` | `fcp_password` | Database password |
| `REDIS_PASSWORD` | `redis_password` | Redis password |

---

## 📡 API Endpoints

### Authentication
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/send-otp` | Send/resend OTP |
| POST | `/api/auth/verify-otp` | Verify OTP → get JWT |
| POST | `/api/auth/login` | Login with email + password |
| GET | `/api/auth/me` | Get current user |

### Contracts
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/contracts/upload` | Upload PDF or DOCX |
| GET | `/api/contracts/` | List user's contracts |
| GET | `/api/contracts/{id}` | Get contract details |
| DELETE | `/api/contracts/{id}` | Delete contract |

### Analysis
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/analysis/run` | Run AI analysis on contract |
| GET | `/api/analysis/gap/{contract_id}` | Get gap analysis results |

### Clauses
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/clauses/{contract_id}` | Get clauses (filterable) |
| GET | `/api/clauses/detail/{clause_id}` | Get single clause |

### Review
| Method | Endpoint | Description |
|---|---|---|
| PATCH | `/api/review/{clause_id}` | Update review status/comment |
| GET | `/api/review/contract/{contract_id}` | Get pending review queue |

### Export
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/export/report/{contract_id}` | Download DOCX analysis report |

Full interactive docs: http://localhost:8000/api/docs

---

## 🧪 Running Tests

### Unit Tests

```bash
# Install dependencies locally (or run inside container)
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# Run unit tests
pytest ../tests/unit/ -v

# Or run inside Docker
docker-compose exec backend pytest /app/../tests/unit/ -v
```

### Accuracy Evaluation

```bash
# Evaluate extraction accuracy against 30 synthetic contracts
cd tests
python evaluate_accuracy.py

# Or inside Docker
docker-compose exec backend python /app/../tests/evaluate_accuracy.py
```

This prints:
- Precision, Recall, F1 per clause type
- Macro/Micro averages
- Risk scoring accuracy
- Confusion matrix

---

## 🏗️ Project Structure

```
finance-contract-platform/
├── backend/                    # FastAPI Python backend
│   ├── app/
│   │   ├── api/                # Route handlers
│   │   │   ├── auth.py         # Authentication endpoints
│   │   │   ├── contracts.py    # Contract upload/management
│   │   │   ├── clauses.py      # Clause retrieval
│   │   │   ├── analysis.py     # Analysis triggers
│   │   │   ├── review.py       # Human review
│   │   │   └── export.py       # DOCX report export
│   │   ├── core/               # Config, DB, Redis, Security
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   └── services/
│   │       ├── rule_engine.py      # PRIMARY: regex + keyword extraction
│   │       ├── embedding_service.py # SECONDARY: sentence-transformers similarity
│   │       ├── llm_service.py       # TERTIARY: LLM explanations/suggestions
│   │       ├── analysis_service.py  # Orchestration pipeline
│   │       ├── gap_analysis.py      # Gap detection
│   │       ├── file_service.py      # PDF/DOCX text extraction
│   │       ├── export_service.py    # DOCX report generation
│   │       └── email_service.py     # OTP email delivery
│   ├── alembic/                # Database migrations
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                   # Next.js 14 React frontend
│   ├── src/
│   │   ├── app/
│   │   │   ├── auth/           # Login/Register/OTP pages
│   │   │   ├── dashboard/      # Contract upload and list
│   │   │   ├── clauses/        # Clause explorer with filters
│   │   │   ├── gaps/           # Gap analysis visualization
│   │   │   └── review/         # Human review queue
│   │   ├── components/
│   │   │   └── layout/         # Sidebar navigation
│   │   ├── lib/api.ts          # Axios API client
│   │   └── types/              # TypeScript type definitions
│   ├── Dockerfile
│   └── package.json
├── datasets/
│   ├── standard_clauses.json   # Standard/strict/lenient clause templates
│   └── synthetic_contracts.json # 30 labeled training contracts
├── tests/
│   ├── unit/
│   │   └── test_clause_extraction.py   # Unit tests
│   └── evaluate_accuracy.py            # Precision/Recall/F1 evaluation
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🧠 AI Architecture

The platform uses a **3-tier hybrid AI approach**:

### Tier 1: Rule-Based Engine (Primary)
- Regex pattern matching per clause type
- Keyword frequency scoring (primary + secondary keywords)
- Risk rules with pattern matching for high/medium/low
- Fast, deterministic, no external dependencies
- **Files**: `backend/app/services/rule_engine.py`

### Tier 2: Embedding Similarity (Secondary)
- `sentence-transformers` with `all-MiniLM-L6-v2` model
- Compares extracted clauses against standard templates from `datasets/standard_clauses.json`
- Produces a similarity score (0–1) indicating how standard the clause language is
- Low similarity = non-standard = higher risk flag
- **Files**: `backend/app/services/embedding_service.py`

### Tier 3: LLM Explanations (Tertiary)
- Only triggered for medium/high risk clauses
- Provides human-readable explanation + specific improvement suggestion
- Supports OpenAI GPT-4o-mini, Anthropic Claude 3 Haiku, or mock (rule-based templates)
- Configure via `AI_PROVIDER` env variable
- **Files**: `backend/app/services/llm_service.py`

---

## 🎨 Clause Types Detected

| Type | Example Keywords |
|---|---|
| Indemnity | indemnify, hold harmless, defend |
| SLA | service level, uptime, availability, 99.9% |
| Termination | terminate, notice period, cure period |
| Liability | limitation of liability, cap, aggregate |
| Confidentiality | confidential, NDA, non-disclosure, trade secret |
| Renewal | auto-renewal, successive term, non-renewal notice |
| Payment Terms | net 30, invoice, late payment, billing |

---

## 🚨 Risk Levels

| Level | Meaning |
|---|---|
| **HIGH** | Unlimited scope, no caps, immediate termination, perpetual obligations |
| **MEDIUM** | Standard terms with some unfavorable conditions |
| **LOW** | Balanced, capped, mutual protections in place |

---

## 🐳 Docker Services

| Service | Port | Description |
|---|---|---|
| `frontend` | 3000 | Next.js UI |
| `backend` | 8000 | FastAPI + AI engine |
| `postgres` | 5432 | PostgreSQL 15 |
| `redis` | 6379 | Redis 7 (OTP cache) |

---

## 📊 Datasets

### `datasets/standard_clauses.json`
For each of 7 clause types, includes:
- `standard` version (balanced, market-standard language)
- `strict` version (one-sided, high-risk language)
- `lenient` version (favorable, low-risk language)
- `keywords` list
- `risk_rules` with high/low indicators

Used by the embedding service for similarity comparison.

### `datasets/synthetic_contracts.json`
30 labeled synthetic contracts with:
- Contract text containing various clause types
- Ground truth labels: `{clause_type: {present: bool, risk: "low"|"medium"|"high"}}`
- Overall risk level
- List of missing clauses

Used by `tests/evaluate_accuracy.py` for performance evaluation.

---

## 🔒 Security Notes

- JWT tokens expire after 24 hours
- OTPs expire after 5 minutes (configurable via `OTP_EXPIRE_SECONDS`)
- All file uploads validated for type and size (max 20MB)
- User data is scoped — users can only see their own contracts
- **Change `SECRET_KEY` in production!**

---

## 📝 License

MIT License — use freely for commercial and personal projects.
