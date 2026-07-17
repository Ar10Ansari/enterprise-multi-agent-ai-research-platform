# Testing Guide — Enterprise Multi-Agent AI Research Platform

This guide outlines our testing philosophy, fixtures lifecycle, test runner commands, and coverage goals.

---

## 🧪 Testing Philosophy

We split our testing framework into two explicit boundaries:

1. **Unit Tests**: Fast, isolated validations of domain logic, value objects validation, and agent state mutations. No networking, filesystem accesses, or database connections. All LLM endpoints are mocked using `MockLLMProvider`.
2. **Integration Tests**: Verify database saving/restores, pgvector similarity retrievals, WebSocket event streaming loops, and the full LangGraph routing topology.

---

## 🏃 Running Tests

Execute test runs from the `backend` directory using `pytest`.

### 1. Run Complete Test Suite
```bash
cd backend
pytest
```

### 2. Run Only Unit Tests
```bash
pytest -m unit
```

### 3. Run Only Integration Tests
```bash
pytest -m integration
```

### 4. Run a Specific Test File
```bash
pytest tests/unit/orchestration/test_engine.py
```

---

## 🧠 Mocking LLM Output

To keep testing fast, reproducible, and offline-compatible, we avoid direct API requests. Instead, we use `MockLLMProvider` (found in `tests/conftest.py` or `app/agents/providers.py`).

### Standard Mock Example
The mock provider allows queuing a series of expected JSON string outputs matching downstream agent schemas:
```python
from app.agents.providers import MockLLMProvider

def test_custom_agent_behavior():
    mock_responses = [
        '{"tasks": [{"id": "t1", "description": "Research"}], "priorities": ["t1"]}',
        '{"reasoning": "Completed research", "findings": []}'
    ]
    provider = MockLLMProvider(responses=mock_responses)
    
    # Inject into context factory and run
```

---

## 📊 Code Coverage Analysis

We use `pytest-cov` to audit test completeness. The default coverage configuration is declared in `pyproject.toml`.

### 1. Generate Coverage Report
```bash
pytest --cov=app --cov-report=term-missing
```

### 2. Quality Gates
We enforce a **85% code coverage minimum** in our CI release cycles. Code regions excluded from coverage (e.g. abstract interfaces, boilerplate type checkers) are annotated with `# pragma: no cover`.
