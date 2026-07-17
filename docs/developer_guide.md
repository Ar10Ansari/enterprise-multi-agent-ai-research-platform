# Developer Guide — Enterprise Multi-Agent AI Research Platform

This guide is designed to onboard developers setting up the local codebase, running checks, and refactoring agent graphs.

---

## 🛠️ Local Environment Workspace

The project is structured as a monorepo with separate backend and frontend folders:

- **Backend**: FastAPI + LangGraph + SQLAlchemy + Alembic
- **Frontend**: React 19 + TypeScript + Vite + Tailwind CSS v4

---

## 🐍 Backend Core Setup

### 1. Python Environment Initialization
Ensure Python >= 3.12 is installed. Create a virtual environment and install project dependencies in editable development mode:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### 2. local Database Bootstrapping
You will need PostgreSQL with `pgvector` and Redis. You can run these using Docker Compose:
```bash
# From workspace root
docker-compose up -d postgres redis
```

After database initialization, run the database migrations:
```bash
cd backend
alembic upgrade head
```

### 3. Running FastAPI Server Locally
Start the server in reload/debug mode:
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## ⚛️ Frontend UI Setup

The frontend application uses modern React and Vite compiling.

### 1. Dependency Installation
Ensure Node.js (>= 20) is installed. Run:
```bash
cd frontend
npm install
```

### 2. Running Vite Development Server
Start the development server:
```bash
npm run dev
```
The application will serve on `http://localhost:5173`.

---

## ⚡ Engineering Quality Assurances

To maintain the senior portfolio engineering quality, execute formatting and code check suites before committing.

### 1. Python Formatting & Linting (Ruff)
Ruff is configured in `pyproject.toml` with strict rules (e.g., bugbear, imports sorting, clean class attributes):
```bash
# Run lint check
ruff check

# Apply automatic fixes
ruff check --fix

# Auto format files
ruff format
```

### 2. Python Type Verification (MyPy)
Verify that static annotations are correct:
```bash
mypy app
```

### 3. Frontend Linting & Build Checks
We use Oxlint for fast, modern React static linting:
```bash
# Run lint checks
npm run lint

# Run type checker and compiler build
npm run build
```

---

## 📈 LangGraph Development & Debugging

When adding or refactoring agent nodes:

1. **State Modifications**: Ensure all state attributes in `app/orchestration/state.py` are properly annotated with custom merge/append reducers if they represent lists or dictionaries.
2. **Deterministic Routes**: All routing decisions must be declared inside `app/orchestration/routing.py` using pure, testable functions, allowing them to be fully unit tested without graph runs.
3. **Local Mocks**: Test agent changes using `MockLLMProvider` response blocks inside the unit test suite before launching expensive API client requests.
