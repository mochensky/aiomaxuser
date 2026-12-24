from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..enums import ScheduledAction, TranscriptionStatus, TypingAction
from ._utils import as_dict, as_ids, as_int, as_optional_int, as_optional_str, as_str
from .chat import Chat
from .message import Message
from .reactions import Reactions


@dataclass
class Typing:
    chat_id: int
    user_id: int
    action: TypingAction = TypingAction.TEXT

    @classmethod
    def parse(cls, data: Any) -> "Typing":
        data = as_dict(data)
        return cls(
            chat_id=as_int(data.get("chatId")),
            user_id=as_int(data.get("userId")),
            action=TypingAction(as_str(data.get("type"))),
        )


@dataclass
class ReadMark:
    chat_id: int
    user_id: int
    time: int
    unread_count: Optional[int] = None
    marked_unread: bool = False

    @classmethod
    def parse(cls, data: Any) -> "ReadMark":
        data = as_dict(data)
        return cls(
            chat_id=as_int(data.get("chatId")),
            user_id=as_int(data.get("userId")),
            time=as_int(data.get("mark")),
            unread_count=as_optional_int(data.get("unread")),
            marked_unread=bool(data.get("setAsUnread")),
        )


@dataclass
class DeletedMessages:
    chat: Chat
    message_ids: List[int] = field(default_factory=list)
    post_id: Optional[int] = None

    @property
    def chat_id(self) -> int:
        return self.chat.id

    @classmethod
    def parse(cls, data: Any) -> "DeletedMessages":
        data = as_dict(data)
        return cls(
            chat=Chat.parse(data.get("chat")),
            message_ids=as_ids(data.get("messageIds")),
            post_id=as_optional_int(data.get("postId")),
        )


@dataclass
class ReactionsUpdate:
    chat_id: int
    message_id: int
    reactions: Reactions
    is_mine: bool = False
    post_id: Optional[int] = None

    @classmethod
    def parse(cls, data: Any, is_mine: bool = False) -> "ReactionsUpdate":
        data = as_dict(data)
        return cls(
            chat_id=as_int(data.get("chatId")),
            message_id=as_int(data.get("messageId")),
            reactions=Reactions.parse(data.get("reactionInfo") if is_mine else data),
            is_mine=is_mine,
            post_id=as_optional_int(data.get("postId")),
        )


@dataclass
class ScheduledUpdate:
    chat_id: int
    action: ScheduledAction
    message: Optional[Message] = None
    message_ids: List[int] = field(default_factory=list)

    @classmethod
    def parse(cls, data: Any) -> "ScheduledUpdate":
        data = as_dict(data)
        chat_id = as_int(data.get("chatId"))
        message = data.get("message")
        parsed = Message.parse(message, chat_id) if isinstance(message, dict) else None
        return cls(
            chat_id=chat_id,
            action=ScheduledAction(as_int(data.get("updateTypeId"))),
            message=parsed,
            message_ids=as_ids(data.get("messageIds")) or ([parsed.id] if parsed else []),
        )


@dataclass
class IncomingCall:
    caller_id: int
    chat_id: int
    conversation_id: str
    is_video: bool = False
    join_link: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def parse(cls, data: Any) -> "IncomingCall":
        data = as_dict(data)
        return cls(
            caller_id=as_int(data.get("callerId")),
            chat_id=as_int(data.get("chatId")),
            conversation_id=as_str(data.get("conversationId")),
            is_video=as_str(data.get("type")) == "VIDEO",
            join_link=as_optional_str(data.get("joinLink")),
            raw=data,
        )


@dataclass
class Transcription:
    media_id: int
    status: TranscriptionStatus
    text: Optional[str] = None
    chat_id: int = 0
    message_id: int = 0

    @classmethod
    def parse(cls, data: Any) -> "Transcription":
        data = as_dict(data)
        return cls(
            media_id=as_int(data.get("mediaId")),
            status=TranscriptionStatus(as_int(data.get("transcriptionStatus"))),
            text=as_optional_str(data.get("transcription")),
            chat_id=as_int(data.get("chatId")),
            message_id=as_int(data.get("messageId")),
        )


@dataclass
class PinnedState:
    chat_id: int
    total: int = 0
    last_message_id: Optional[int] = None
    changed_message_ids: List[int] = field(default_factory=list)
    update_time: Optional[int] = None

    @classmethod
    def parse(cls, data: Any) -> "PinnedState":
        data = as_dict(data)
        return cls(
            chat_id=as_int(as_dict(data.get("chatId")).get("primaryId")),
            total=as_int(data.get("totalPinnedMessagesCount")),
            last_message_id=as_optional_int(data.get("lastPinnedMessageId")),
            changed_message_ids=as_ids(data.get("changedPinnedMessageIds")),
            update_time=as_optional_int(data.get("lastPinnedUpdateTime")),
        )


@dataclass
class Draft:
    chat_id: Optional[int] = None
    user_id: Optional[int] = None
    text: str = ""
    reply_to: Optional[int] = None
    time: int = 0
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def parse(cls, data: Any) -> "Draft":
        data = as_dict(data)
        draft = as_dict(data.get("draft"))
        return cls(
            chat_id=as_optional_int(data.get("chatId")),
            user_id=as_optional_int(data.get("userId")),
            text=as_str(draft.get("text")),
            reply_to=as_optional_int(draft.get("replyTo")),
            time=as_int(data.get("time")),
            raw=data,
        )
