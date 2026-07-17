# Contributing Guide — Enterprise Multi-Agent AI Research Platform

Thank you for contributing. To maintain production-ready standards matching top-tier enterprise AI teams, follow these rules.

---

## 🌲 Branching Strategy

- **`main`**: Production branch. It must remain stable at all times. Direct commits to `main` are restricted.
- **Feature Branches**: Create feature branches off `main` with clear, semantic names:
  - `feat/agent-name`
  - `fix/memory-leak-issue`
  - `perf/query-optimization`
  - `docs/api-guide`

---

## ✍️ Commit Standards

We enforce the **Conventional Commits** standard to automate changelogs and release steps. Commit messages must be structured as follows:

```
<type>(<scope>): <short summary>

[optional body description]
```

### Commit Types
- `feat`: A new orchestrator feature or agent tool.
- `fix`: A bug fix (e.g. websocket cleanup, type error).
- `docs`: Documentation updates.
- `style`: Formatting, missing semi-colons, style fixes (no production changes).
- `refactor`: Code changes that neither fix a bug nor add a feature.
- `perf`: Performance optimizations (e.g. parallel node executions).
- `test`: Adding or correcting tests.
- `ci`: CI pipeline config modifications (e.g. GitHub Actions).

### Example Commit Message
```
feat(graphs): add step count loop guard to routing decisions

Prevents infinite routing loops by terminating the agent graph iteration
if step count exceeds 25 cycles.
```

---

## 🔄 Pull Request Protocol

Before submitting a Pull Request for review:

1. **Format Code**: Run formatting tools locally:
   - Backend: `ruff check --fix` and `ruff format`
   - Frontend: `npm run lint` and `npm run build`
2. **Execute Tests**: Verify that the entire test suite passes without warnings:
   - Backend: `pytest`
3. **Verify Local Compilations**: Ensure the TypeScript React application builds cleanly.
4. **Pull Requests**:
   - Provide a clear explanation of what was changed and the engineering trade-offs made.
   - Attach test snapshots or logs confirming successful execution.
   - Wait for automated CI pipelines to pass green before requesting reviews.
