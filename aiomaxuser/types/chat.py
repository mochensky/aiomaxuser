from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..enums import AdminPermission, ChatType
from ._utils import as_dict, as_ids, as_int, as_optional_int, as_optional_str, as_str
from .message import Message


@dataclass
class ChatAdmin:
    user_id: int
    permissions: AdminPermission = AdminPermission.NONE
    inviter_id: Optional[int] = None
    alias: Optional[str] = None

    @classmethod
    def parse(cls, data: Any) -> "ChatAdmin":
        data = as_dict(data)
        return cls(
            user_id=as_int(data.get("id")),
            permissions=AdminPermission(as_int(data.get("permissions"))),
            inviter_id=as_optional_int(data.get("inviterId")),
            alias=as_optional_str(data.get("alias")),
        )


@dataclass
class Chat:
    id: int
    type: ChatType
    title: str = ""
    status: str = ""
    owner_id: Optional[int] = None
    participants: Dict[int, int] = field(default_factory=dict)
    participants_count: int = 0
    admin_ids: List[int] = field(default_factory=list)
    icon_url: Optional[str] = None
    link: Optional[str] = None
    created: Optional[int] = None
    modified: Optional[int] = None
    join_time: Optional[int] = None
    last_message: Optional[Message] = None
    pinned_message: Optional[Message] = None
    unread_count: int = 0
    marked_unread: bool = False
    description: Optional[str] = None
    access: str = ""
    admins: Dict[int, ChatAdmin] = field(default_factory=dict)
    options: Dict[str, bool] = field(default_factory=dict)
    messages_count: int = 0
    blocked_count: int = 0
    join_requests_count: int = 0
    invited_by: Optional[int] = None
    has_bots: bool = False
    pinned_message_hidden: bool = False
    organization_ids: List[int] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def is_dialog(self) -> bool:
        return self.type == ChatType.DIALOG

    @property
    def is_unread(self) -> bool:
        return self.marked_unread or self.unread_count > 0

    def companion_id(self, my_id: int) -> Optional[int]:
        if not self.is_dialog:
            return None
        return next((user_id for user_id in self.participants if user_id != my_id), None)

    @classmethod
    def parse(cls, data: Any) -> "Chat":
        data = as_dict(data)
        chat_id = as_int(data.get("id"))
        last_message = data.get("lastMessage")
        pinned_message = data.get("pinnedMessage")
        participants = {as_int(user_id): as_int(time) for user_id, time in as_dict(data.get("participants")).items()}
        return cls(
            id=chat_id,
            type=ChatType(as_str(data.get("type"))),
            title=as_str(data.get("title")),
            status=as_str(data.get("status")),
            owner_id=as_optional_int(data.get("owner")),
            participants=participants,
            participants_count=as_int(data.get("participantsCount")) or len(participants),
            admin_ids=as_ids(data.get("admins")),
            icon_url=as_optional_str(data.get("baseIconUrl")),
            link=as_optional_str(data.get("link")),
            created=as_optional_int(data.get("created")),
            modified=as_optional_int(data.get("modified")),
            join_time=as_optional_int(data.get("joinTime")),
            last_message=Message.parse(last_message, chat_id) if isinstance(last_message, dict) else None,
            pinned_message=Message.parse(pinned_message, chat_id) if isinstance(pinned_message, dict) else None,
            unread_count=as_int(data.get("newMessages")),
            marked_unread=bool(data.get("markedAsUnread")),
            description=as_optional_str(data.get("description")),
            access=as_str(data.get("access")),
            admins={as_int(user_id): ChatAdmin.parse(admin) for user_id, admin in as_dict(data.get("adminParticipants")).items()},
            options={name: bool(value) for name, value in as_dict(data.get("options")).items()},
            messages_count=as_int(data.get("messagesCount")),
            blocked_count=as_int(data.get("blockedParticipantsCount")),
            join_requests_count=as_int(data.get("pendingJoinRequestsCount")),
            invited_by=as_optional_int(data.get("invitedBy")),
            has_bots=bool(data.get("hasBots")),
            pinned_message_hidden=bool(data.get("hidePinnedMessage")),
            organization_ids=as_ids(as_dict(data.get("subject")).get("organizationIds")),
            raw=data,
        )
