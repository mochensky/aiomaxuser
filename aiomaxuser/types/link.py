from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from ._utils import as_dict, as_int, as_optional_int, as_optional_str, as_str
from .chat import Chat
from .message import Message
from .sticker import StickerSet
from .user import User


@dataclass
class ResolvedLink:
    chat: Optional[Chat] = None
    user: Optional[User] = None
    message: Optional[Message] = None
    sticker_set: Optional[StickerSet] = None
    start_payload: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def parse(cls, data: Any) -> "ResolvedLink":
        data = as_dict(data)
        chat = data.get("chat")
        user = as_dict(data.get("user"))
        contact = user.get("contact")
        parsed_chat = Chat.parse(chat) if isinstance(chat, dict) else None
        chat_id = parsed_chat.id if parsed_chat else 0
        post = data.get("post")
        message = data.get("message")
        post_id = as_optional_int(as_dict(post).get("id"))
        if not isinstance(message, dict):
            message, post_id = post, None
        sticker_set = data.get("stickerSet")
        return cls(
            chat=parsed_chat,
            user=User.parse(contact) if isinstance(contact, dict) else None,
            message=Message.parse(message, chat_id, post_id) if isinstance(message, dict) else None,
            sticker_set=StickerSet.parse(sticker_set) if isinstance(sticker_set, dict) else None,
            start_payload=as_optional_str(data.get("startPayload")),
            raw=data,
        )


@dataclass
class InviteLink:
    id: int
    link: str
    title: Optional[str] = None
    join_count: int = 0

    @classmethod
    def parse(cls, data: Any) -> "InviteLink":
        data = as_dict(data)
        return cls(
            id=as_int(data.get("id")),
            link=as_str(data.get("link")),
            title=as_optional_str(data.get("title")),
            join_count=as_int(data.get("joinCount")),
        )
