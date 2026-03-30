from __future__ import annotations

import json
from pathlib import Path
from threading import RLock
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError


class PersonaSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tone: Literal["Professional", "Friendly", "Academic"] = "Professional"
    detail_level: Literal["Concise", "Detailed"] = "Detailed"
    language_style: Literal["Modern", "Formal"] = "Modern"
    web_search_priority: Literal["High", "Low"] = "Low"


class PromptTuner:
    """
    Centralized runtime prompt tuning service.
    Loads persona settings from config/persona.json with robust fallback behavior.
    """

    def __init__(self, persona_path: str | Path | None = None) -> None:
        self._path = Path(persona_path) if persona_path else Path("config") / "persona.json"
        self._lock = RLock()
        self._settings = self._load_or_default()

    @property
    def settings(self) -> PersonaSettings:
        with self._lock:
            return self._settings.model_copy(deep=True)

    def update(self, payload: dict) -> PersonaSettings:
        with self._lock:
            merged = self._settings.model_dump()
            merged.update(payload)
            validated = PersonaSettings.model_validate(merged)
            self._settings = validated
            self._persist(validated)
            return validated.model_copy(deep=True)

    def _load_or_default(self) -> PersonaSettings:
        default = PersonaSettings()
        if not self._path.exists():
            self._persist(default)
            return default

        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            loaded = PersonaSettings.model_validate(raw)
            return loaded
        except (OSError, json.JSONDecodeError, ValidationError):
            # Corrupt or invalid file -> fallback to safe defaults
            self._persist(default)
            return default

    def _persist(self, settings: PersonaSettings) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(
            json.dumps(settings.model_dump(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

