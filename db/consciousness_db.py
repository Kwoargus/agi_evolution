# db/consciousness_db.py
"""Backward-compatible shim.

The implementation moved to
``agi_evolution.infrastructure.persistence.consciousness_db``
(ADR 0002 phase 1). This module only re-exports; it has no logic.
"""

from agi_evolution.applications.consciousness.consciousness_db import (
    DB_CONFIG,
    SCHEMA,
    TABLE,
    ConsciousnessDB,
)

__all__ = ["ConsciousnessDB", "DB_CONFIG", "SCHEMA", "TABLE"]
