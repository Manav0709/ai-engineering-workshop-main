"""Prompts are code: files with a header (owner, version, changelog) and a
body. The release unit is prompt + model + parameters."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from .schema import json_schema_text


@dataclass
class Prompt:
    name: str
    version: str
    header: dict
    text: str            # body with {{schema}} filled in

    @property
    def label(self) -> str:
        return f"{self.name}@{self.version}"


def load_prompt(path: str | Path = "labs/day1/prompts/extract_v1.md") -> Prompt:
    raw = Path(path).read_text(encoding="utf-8")
    if not raw.startswith("---"):
        raise ValueError(f"{path}: missing header (--- ... ---)")
    _, head, body = raw.split("---", 2)
    header = yaml.safe_load(head) or {}
    for key in ("name", "version", "owner"):
        if key not in header:
            raise ValueError(f"{path}: header is missing '{key}'")
    return Prompt(header["name"], str(header["version"]), header,
                  body.strip().replace("{{schema}}", json_schema_text()))
