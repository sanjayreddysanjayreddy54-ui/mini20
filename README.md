# GenBI – Generative AI-Powered Business Intelligence & Decision Support Assistant

GenBI is an intelligent business intelligence web application designed to help business users upload CSV/Excel datasets, automatically generate interactive KPIs and visualizations, query data in natural language, and receive evidence-based strategic business recommendations.

---

## Project Structure

```text
GenBI/
├── backend/                  # FastAPI REST API
│   ├── app/
│   │   ├── api/              # API endpoints and route versioning
│   │   │   └── v1/           # Version 1 API routes (health, etc.)
│   │   ├── database/         # Database engine and connection
│   │   ├── middleware/       # Custom middleware (CORS, error handlers)
│   │   ├── models/           # SQLAlchemy ORM models (Phase 2+)
│   │   ├── schemas/          # Pydantic validation schemas
│   │   ├── services/         # Business logic & external services
│   │   ├── utils/            # Helper functions & utilities
│   │   └── main.py           # FastAPI application entry point
│   └── run.py                # Server execution script
│
├── frontend/                 # React + Vite + Tailwind CSS Application
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   │   └── common/       # Shared UI primitives (Header, StatusBadge)
│   │   ├── hooks/            # Custom React hooks (useHealthCheck)
│   │   ├── layouts/          # Page layouts (MainLayout)
│   │   ├── pages/            # Application pages (HomePage)
│   │   ├── services/         # API clients (Axios instance, healthService)
│   │   ├── types/            # Type definitions & constants
│   │   ├── utils/            # Helper functions
│   │   ├── App.jsx           # Root application component
│   │   ├── index.css         # Tailwind directives & global styling
│   │   └── main.jsx          # React DOM entry point
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
│
├── data/                     # Data storage
│   ├── sample/               # Sample datasets for testing
│   └── uploads/              # Uploaded user datasets
│
├── tests/                    # Automated testing suite
│   ├── backend/              # Pytest backend tests
│   └── frontend/             # Frontend tests
│
├── docs/                     # Project documentation & architectural blueprints
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variables template
├── .gitignore                # Git ignore rules
└── README.md                 # Project documentation
```

---

## Getting Started

### 1. Prerequisites
- Python 3.10+
- Node.js 18+ and npm

### 2. Backend Setup
1. Open a terminal in the project root:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the FastAPI backend server:
   ```bash
   python backend/run.py
   ```
3. Backend will be live at:
   - API: [http://127.0.0.1:8000](http://127.0.0.1:8000)
   - Interactive Docs (Swagger): [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
   - Health Check: [http://127.0.0.1:8000/api/v1/health](http://127.0.0.1:8000/api/v1/health)

### 3. Frontend Setup
1. Open a new terminal and navigate to `frontend/`:
   ```bash
   cd frontend
   npm install
   ```
2. Start the Vite development server:
   ```bash
   npm run dev
   ```
3. Frontend will be live at:
   - UI: [http://localhost:5173](http://localhost:5173)

---

## Phase 1 Status
- [x] Complete project folder structure
- [x] Modular FastAPI backend scaffolded with CORS & health endpoint
- [x] React + Vite + Tailwind CSS frontend scaffolded
- [x] Frontend-to-Backend live communication verified
