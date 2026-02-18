# Excel Analyzer (Production-Ready)

## 1) Full Project Folder Structure

```text
Excel_Analyzer/
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── config.py
│       ├── main.py
│       ├── models/
│       │   ├── __init__.py
│       │   └── schemas.py
│       └── services/
│           ├── __init__.py
│           ├── cache.py
│           ├── llm_service.py
│           ├── query_service.py
│           └── workbook_service.py
├── frontend/
│   ├── .eslintrc.js
│   ├── babel.config.js
│   ├── package.json
│   ├── vue.config.js
│   ├── public/
│   │   └── index.html
│   └── src/
│       ├── App.vue
│       ├── main.js
│       ├── styles.css
│       ├── components/
│       │   ├── ChatPanel.vue
│       │   ├── FileUpload.vue
│       │   └── WorkbookPreview.vue
│       └── services/
│           └── api.js
└── README.md
```

## 2) Backend Code (FastAPI)
All complete backend files are in `backend/app/` and `backend/requirements.txt`.

### API Endpoints
- `POST /upload`
  - Accepts `.xlsx`, `.xls`, `.csv`
  - Parses multi-sheet workbooks via pandas
  - Computes schema + summary + stats + preview
  - Caches parsed workbook in-memory TTL cache
- `POST /ask`
  - Accepts `file_id`, `question`, `preferred_sheet`
  - Detects simple analytical question patterns
  - Executes direct Python aggregations for low-latency deterministic answers
  - Falls back to OpenRouter streaming completion for explanation/complex reasoning
  - Caches Q&A pairs to avoid redundant LLM calls

## 3) Frontend Code (Vue 3 via Vue CLI)
All complete frontend files are in `frontend/`.

### UX Components
- File upload section
- Sheet selector
- Preview tables per sheet
- Chat interface with streaming answer rendering
- Loading + error states

## 4) `requirements.txt`
Located at: `backend/requirements.txt`.

## 5) `.env` example
Copy and edit:
```bash
cp backend/.env.example backend/.env
```

## 6) Setup Instructions

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run serve
```

Open: `http://localhost:5173`

## 7) Performance Explanation
- **Precomputation on upload**: sheet metadata, schema, missing counts, top categorical values, and numeric summaries are prepared once.
- **Hybrid reasoning**: direct Python execution handles simple aggregations instantly (sum/avg/min/max/count), bypassing LLM latency.
- **Context compression**: large sheets send only summary/statistics + limited samples, not full raw data.
- **Streaming responses**: LLM tokens are streamed directly to UI for minimal perceived latency.
- **Caching**:
  - Workbook cache avoids reparsing for each question.
  - Q&A cache avoids redundant LLM usage for repeated prompts.

## 8) How Optimization Works Internally
- `workbook_service.parse_workbook`: builds workbook object + summary index.
- `workbook_service.compact_context`: limits context payload and optionally prioritizes selected sheet.
- `query_service.try_python_answer`: pattern-based fast path for deterministic analytical operations.
- `llm_service.stream_completion`: async streaming with retry + timeout protection.
- `cache.py`: TTL caches for both workbook and question-answer responses.

## 9) How to Scale Further
- Replace in-memory TTL cache with Redis cluster.
- Persist uploaded workbook summaries to PostgreSQL or object store metadata index.
- Add worker queue (Celery/RQ) for huge-file preprocessing.
- Implement per-tenant quotas and API auth/JWT.
- Add vectorized retrieval over row chunks for very large datasets.
- Horizontal scale behind load balancer; keep API stateless with shared cache/storage.
- Add observability: OpenTelemetry traces + Prometheus metrics + structured logs.

## 10) Best Free OpenRouter Model for This Use Case
Recommended default: **`qwen/qwen-2.5-7b-instruct:free`**

Why:
- Strong instruction-following and tabular reasoning for free tier.
- Good latency/quality balance for structured analytics explanation.
- Reliable enough for streaming Q&A with compact workbook contexts.

If unavailable in your region/account, use another `:free` instruct-capable model in `.env` without code changes.
