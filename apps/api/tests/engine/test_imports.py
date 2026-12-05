import ast
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[2] / "app" / "engine"

FORBIDDEN = {
    "fastapi",
    "starlette",
    "requests",
    "httpx",
    "aiohttp",
    "websockets",
    "uvicorn",
    "socket",
    "sqlite3",
    "psycopg",
    "asyncpg",
    "supabase",
    "orjson",
    "app.store",
    "app.stream",
    "app.routers",
    "app.main",
    "app.deps",
}


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_engine_imports_no_database_network_or_ui_module() -> None:
    files = sorted(ENGINE_DIR.glob("*.py"))
    assert files, "the engine package must contain modules"

    violations: list[str] = []
    for path in files:
        for module in imported_modules(path):
            root = module.split(".")[0]
            if module in FORBIDDEN or root in FORBIDDEN:
                violations.append(f"{path.name} imports {module}")
    assert not violations, "engine must stay pure: " + ", ".join(violations)
