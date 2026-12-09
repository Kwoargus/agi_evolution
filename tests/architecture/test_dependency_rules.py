# tests/architecture/test_dependency_rules.py
"""
[ru] Автоматическая проверка правил зависимостей нового стека.
[en] Automated dependency rules for the new layered stack.

Run with:
    python3 -m unittest tests.architecture.test_dependency_rules -v

The test parses imports with ``ast`` instead of importing every module, so it
also checks optional/heavy imports without requiring torch, pygame or a DB.
"""

from __future__ import annotations

import ast
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ROOT = ROOT / "agi_evolution"

# Allowed target layers for each source layer. Same-layer imports are always
# allowed. Domain is the base and may only depend on itself.
LAYER_ALLOWED = {
    "domain": set(),
    "perception": {"domain"},
    "knowledge": {"domain"},
    "cognition": {"domain", "perception"},
    "runtime": {"domain", "perception", "cognition", "knowledge"},
    "infrastructure": {"domain"},
    "learning": {"domain", "knowledge"},
    "environment": {"domain", "perception"},
    "applications": {
        "domain",
        "perception",
        "knowledge",
        "cognition",
        "runtime",
        "learning",
        "environment",
        "infrastructure",
    },
}

# Layers that must stay importable with the standard library only. They are the
# pure domain/cognition/runtime/environment core of the new stack and must never
# pull in pygame, torch, numpy, psycopg2, sentence_transformers or any other
# third-party package at import time.
PURE_LAYERS = {"domain", "cognition", "runtime", "environment"}

HEAVY_LIBRARIES = {
    "pygame",
    "torch",
    "sentence_transformers",
    "numpy",
    "sympy",
    "psycopg2",
    "scipy",
    "sklearn",
}

LEGACY_PACKAGES = {
    "core",
    "db",
    "models",
    "pipelines",
    "sensors",
    "viz",
    "scripts",
    "experiments",
}


def module_name(path: Path) -> str:
    parts = list(path.relative_to(ROOT).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def layer_of(module: str):
    parts = module.split(".")
    if len(parts) < 2 or parts[0] != "agi_evolution":
        return None
    return parts[1]


def iter_imports(path: Path):
    """Yield ``(line, module)`` for every import in a Python file."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                current = module_name(path).split(".")
                base = current if path.name == "__init__.py" else current[:-1]
                if node.level > len(base):
                    continue
                prefix = base[: len(base) - node.level + 1]
                module = ".".join(prefix + ([node.module] if node.module else []))
            else:
                module = node.module or ""
            if module:
                yield node.lineno, module


def new_stack_modules():
    return sorted(PACKAGE_ROOT.rglob("*.py"))


class DependencyRuleTests(unittest.TestCase):
    def test_layers_only_import_allowed_layers(self):
        violations = []
        for path in new_stack_modules():
            source_layer = layer_of(module_name(path))
            if source_layer is None:
                continue
            for line, imported in iter_imports(path):
                target_layer = layer_of(imported)
                if target_layer is None or target_layer == source_layer:
                    continue
                if target_layer not in LAYER_ALLOWED.get(source_layer, set()):
                    violations.append(
                        f"{path.relative_to(ROOT)}:{line}: "
                        f"{source_layer} -> {target_layer} ({imported})"
                    )
        self.assertEqual(violations, [], "\n".join(violations))

    def test_pure_layers_are_standard_library_only(self):
        stdlib = set(sys.stdlib_module_names)
        violations = []
        for layer in sorted(PURE_LAYERS):
            for path in (PACKAGE_ROOT / layer).rglob("*.py"):
                for line, imported in iter_imports(path):
                    root = imported.split(".")[0]
                    if root == "agi_evolution" or root in stdlib:
                        continue
                    kind = "heavy" if root in HEAVY_LIBRARIES else "third-party"
                    violations.append(
                        f"{path.relative_to(ROOT)}:{line}: {kind} import {imported}"
                    )
        self.assertEqual(violations, [], "\n".join(violations))

    def test_new_stack_does_not_import_legacy_packages(self):
        violations = []
        for path in new_stack_modules():
            for line, imported in iter_imports(path):
                if imported.split(".")[0] in LEGACY_PACKAGES:
                    violations.append(
                        f"{path.relative_to(ROOT)}:{line}: legacy import {imported}"
                    )
        self.assertEqual(violations, [], "\n".join(violations))

    def test_bot_schema_migration_lives_in_infrastructure(self):
        migration = (
            PACKAGE_ROOT
            / "infrastructure"
            / "persistence"
            / "migrations"
            / "0002_bot_tables.sql"
        )
        self.assertTrue(migration.is_file(), migration)
        self.assertIn("CREATE TABLE IF NOT EXISTS agi_evolution.bots", migration.read_text(encoding="utf-8"))

    def test_new_stack_imports_without_heavy_dependencies(self):
        code = (
            "import sys\n"
            "import agi_evolution.runtime.agent\n"
            "import agi_evolution.runtime.cognitive_cycle\n"
            "import agi_evolution.runtime.action_executor\n"
            "import agi_evolution.cognition\n"
            "import agi_evolution.knowledge\n"
            "import agi_evolution.knowledge.graphs\n"
            "import agi_evolution.perception\n"
            "import agi_evolution.environment\n"
            "import agi_evolution.environment.universe\n"
            "import agi_evolution.infrastructure.repositories.bot_repository\n"
            "import agi_evolution.applications.training\n"
            "heavy = [name for name in ("
            "'pygame', 'torch', 'sentence_transformers', 'numpy', 'sympy', 'psycopg2'"
            ") if name in sys.modules]\n"
            "print(','.join(heavy))\n"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "", result.stdout)


if __name__ == "__main__":
    unittest.main()
