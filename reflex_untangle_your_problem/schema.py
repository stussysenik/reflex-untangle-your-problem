"""Validated shape of the NIM response — the Pydantic port of the Zod schemas.

This is the single source of truth for what a well-formed "menu" looks like.
Field names mirror the model's JSON contract (camelCase) so validation runs
directly on the parsed response; the State layer maps these into snake_case
dataclasses for the UI.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class MenuItem(BaseModel):
    """One actionable task deconstructed from the brain dump."""

    dishName: str = Field(min_length=1)
    quantity: str = Field(min_length=1)
    sourceTrigger: str = Field(min_length=1)
    expertAdvice: str = Field(min_length=1)


class Signals(BaseModel):
    """Personalization signals that drive session color + motion."""

    mood: Literal["anxious", "overwhelmed", "motivated", "neutral"]
    energy: Literal["low", "medium", "high"]
    domain: Literal["work", "personal", "mixed"]
    language: str = "en"


class Menu(BaseModel):
    """The full deconstruction: a menu of items plus its signals."""

    items: list[MenuItem] = Field(min_length=1, max_length=12)
    signals: Signals
