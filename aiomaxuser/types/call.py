from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from ._utils import as_dict, as_ids, as_int, as_list, as_optional_str, as_str, to_datetime


@dataclass
class Call:
    id: int
    chat_id: int
    caller_id: int
    is_video: bool = False
    hangup_type: str = ""
    time: int = 0
    duration: int = 0
    join_link: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def date(self) -> Optional[datetime]:
        return to_datetime(self.time)

    @classmethod
    def parse(cls, data: Any) -> "Call":
        data = as_dict(data)
        return cls(
            id=as_int(data.get("historyId")),
            chat_id=as_int(data.get("chatId")),
            caller_id=as_int(data.get("callerId")),
            is_video=as_str(data.get("callType")) == "VIDEO",
            hangup_type=as_str(data.get("hangupType")),
            time=as_int(data.get("time")),
            duration=as_int(data.get("durationMs")),
            join_link=as_optional_str(data.get("joinLink")),
            raw=data,
        )


@dataclass
class CallHistoryUpdate:
    calls: List[Call] = field(default_factory=list)
    removed_ids: List[int] = field(default_factory=list)

    @classmethod
    def parse(cls, data: Any) -> "CallHistoryUpdate":
        data = as_dict(data)
        calls = [Call.parse(item) for item in as_list(data.get("callHistoryItems"))]
        ids = as_ids(data.get("historyIds"))
        if as_str(data.get("action")) == "REMOVE":
            return cls(removed_ids=ids or [call.id for call in calls])
        return cls(calls=calls)
