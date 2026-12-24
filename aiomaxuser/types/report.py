from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ReportReason:
    id: int
    title: str = ""
