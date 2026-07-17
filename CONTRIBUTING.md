# Contributing to the Multi-Agent AI Research Platform

Thank you for your interest in contributing to this project! To maintain high engineering standards, we enforce strict linting, formatting, type checking, and test coverage.

## 🧭 Getting Started

Please read the complete [Contributing Guide](docs/contributing_guide.md) for details on branch naming, code style standards, and pull request workflows.

## ⚡ Quick Rules

1. **Branch Names**: Feature branches should use `feat/` prefix, bug fixes `fix/`, and refactoring `refactor/`.
2. **Conventional Commits**: Ensure commit messages follow the conventional commit format (e.g. `feat(agents): add new planner node`).
3. **Pre-commit Hooks**: Install pre-commit hooks before committing changes:
   ```bash
   pre-commit install
   ```
4. **Validation Pass**: Ensure all tests and linters pass cleanly before pushing:
   - Backend checks: `ruff check`, `ruff format`, `mypy app`, and `pytest`
   - Frontend checks: `npm run lint` and `npm run build`
