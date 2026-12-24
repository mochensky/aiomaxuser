from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from ._utils import as_dict, as_int, as_optional_str, to_datetime
from .attachments import Attachment


@dataclass
class Story:
    id: int
    owner_id: int
    media: Attachment
    time: int = 0
    expiration: int = 0
    views: int = 0
    reactions_count: int = 0
    my_reaction: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def date(self) -> Optional[datetime]:
        return to_datetime(self.time)

    @classmethod
    def parse(cls, data: Any) -> "Story":
        data = as_dict(data)
        return cls(
            id=as_int(data.get("id")),
            owner_id=as_int(as_dict(data.get("owner")).get("ownerId")),
            media=Attachment.parse(data.get("media")),
            time=as_int(data.get("time")),
            expiration=as_int(data.get("expiration")),
            views=as_int(data.get("viewsCount")),
            reactions_count=as_int(data.get("reactionsCount")),
            my_reaction=as_optional_str(as_dict(data.get("reaction")).get("id")),
            raw=data,
        )


@dataclass
class StoryOwner:
    owner_id: int
    total: int = 0
    read: int = 0
    update_time: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def has_unread(self) -> bool:
        return self.read < self.total

    @classmethod
    def parse(cls, data: Any) -> "StoryOwner":
        data = as_dict(data)
        return cls(
            owner_id=as_int(as_dict(data.get("owner")).get("ownerId")),
            total=as_int(data.get("totalCount")),
            read=as_int(data.get("readCount")),
            update_time=as_int(data.get("updateTime")) or None,
            raw=data,
        )


@dataclass
class StoriesFeed:
    owners: List[StoryOwner] = field(default_factory=list)
    cursor: Optional[str] = None

    @property
    def has_more(self) -> bool:
        return bool(self.cursor)


@dataclass
class StoryViewer:
    user_id: int
    reaction: Optional[str] = None

    @classmethod
    def parse(cls, data: Any) -> "StoryViewer":
        data = as_dict(data)
        return cls(
            user_id=as_int(data.get("userId")),
            reaction=as_optional_str(as_dict(data.get("reaction")).get("id")),
        )
