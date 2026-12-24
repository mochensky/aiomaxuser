from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..transport.protocol import Int64
from ._utils import as_dict, as_ids, as_optional_str, as_str

ALL_CHATS_FOLDER_ID = "all.chat.folder"


@dataclass
class Folder:
    id: str
    title: str = ""
    emoji: Optional[str] = None
    chat_ids: List[int] = field(default_factory=list)
    excluded_ids: List[int] = field(default_factory=list)
    pinned_ids: List[int] = field(default_factory=list)
    filters: List[int] = field(default_factory=list)
    options: List[int] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def parse(cls, data: Any) -> "Folder":
        data = as_dict(data)
        return cls(
            id=as_str(data.get("id")),
            title=as_str(data.get("title")),
            emoji=as_optional_str(data.get("emoji")),
            chat_ids=as_ids(data.get("include")),
            excluded_ids=as_ids(data.get("exclude")),
            pinned_ids=as_ids(data.get("favorites")),
            filters=as_ids(data.get("filters")),
            options=as_ids(data.get("options")),
            raw=data,
        )

    def to_request(self) -> Dict[str, Any]:
        request: Dict[str, Any] = {"id": self.id, "title": self.title}
        if self.emoji:
            request["emoji"] = self.emoji
        request["include"] = [Int64(chat_id) for chat_id in self.chat_ids]
        request["exclude"] = [Int64(chat_id) for chat_id in self.excluded_ids if chat_id not in self.chat_ids]
        request["favorites"] = [Int64(chat_id) for chat_id in self.pinned_ids]
        request["filters"] = [int(value) for value in self.filters]
        request["options"] = [int(value) for value in self.options]
        return request
