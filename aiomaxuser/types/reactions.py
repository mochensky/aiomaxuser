from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ._utils import as_dict, as_int, as_list, as_optional_int, as_optional_str, as_str


@dataclass
class Reactions:
    counters: Dict[str, int] = field(default_factory=dict)
    total: int = 0
    my_reaction: Optional[str] = None

    @classmethod
    def parse(cls, data: Any) -> "Reactions":
        data = as_dict(data)
        counters = {}
        for counter in as_list(data.get("counters")):
            counter = as_dict(counter)
            reaction = as_str(counter.get("reaction"))
            if reaction:
                counters[reaction] = as_int(counter.get("count"))
        return cls(counters=counters, total=as_int(data.get("totalCount")), my_reaction=as_optional_str(data.get("yourReaction")))


@dataclass
class ReactionUser:
    user_id: int
    reaction: str

    @classmethod
    def parse(cls, data: Any) -> "ReactionUser":
        data = as_dict(data)
        return cls(user_id=as_int(data.get("userId")), reaction=as_str(data.get("reaction")))


@dataclass
class ChatReactions:
    enabled: bool = True
    limit: Optional[int] = None
    included: Optional[bool] = None
    reactions: List[str] = field(default_factory=list)

    @classmethod
    def parse(cls, data: Any) -> "ChatReactions":
        data = as_dict(data)
        return cls(
            enabled=bool(data.get("isActive")),
            limit=as_optional_int(data.get("count")),
            included=data.get("included"),
            reactions=[as_str(reaction) for reaction in as_list(data.get("reactionIds"))],
        )
