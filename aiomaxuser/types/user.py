from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..enums import ProfileOption
from ._utils import as_dict, as_ids, as_int, as_list, as_optional_int, as_optional_str, as_str
from .attachments import Attachment
from .message import Element

BOT_FLAG = 2
CONTACT_FLAG = 512


@dataclass
class User:
    id: int
    first_name: str = ""
    last_name: str = ""
    phone: Optional[int] = None
    description: Optional[str] = None
    link: Optional[str] = None
    photo_url: Optional[str] = None
    photo_id: Optional[int] = None
    account_status: int = 0
    update_time: Optional[int] = None
    options: List[str] = field(default_factory=list)
    flags: int = 0
    status: str = ""
    country: Optional[str] = None
    registration_time: Optional[int] = None
    web_app: Optional[str] = None
    organization_ids: List[int] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def full_name(self) -> str:
        return " ".join(part for part in (self.first_name, self.last_name) if part) or str(self.id)

    @property
    def is_contact(self) -> bool:
        return bool(self.flags & CONTACT_FLAG)

    @property
    def is_bot(self) -> bool:
        return bool(self.flags & BOT_FLAG)

    @property
    def is_blocked(self) -> bool:
        return self.status == "BLOCKED"

    @classmethod
    def parse(cls, data: Any) -> "User":
        data = as_dict(data)
        names = [as_dict(name) for name in as_list(data.get("names"))]
        name = names[0] if names else {}
        return cls(
            id=as_int(data.get("id")),
            first_name=as_str(name.get("firstName")),
            last_name=as_str(name.get("lastName")),
            phone=as_optional_int(data.get("phone")),
            description=as_optional_str(data.get("description")),
            link=as_optional_str(data.get("link")),
            photo_url=as_optional_str(data.get("baseUrl")),
            photo_id=as_optional_int(data.get("photoId")),
            account_status=as_int(data.get("accountStatus")),
            update_time=as_optional_int(data.get("updateTime")),
            options=[option for option in as_list(data.get("options")) if isinstance(option, str)],
            flags=as_int(data.get("flags")),
            status=as_str(data.get("status")),
            country=as_optional_str(data.get("country")),
            registration_time=as_optional_int(data.get("registrationTime")),
            web_app=as_optional_str(data.get("webApp")),
            organization_ids=as_ids(data.get("organizationIds")),
            raw=data,
        )


@dataclass
class Profile(User):
    profile_options: List[int] = field(default_factory=list)

    @property
    def has_password(self) -> bool:
        return ProfileOption.HAS_PASSWORD in self.profile_options

    @classmethod
    def parse(cls, data: Any) -> "Profile":
        data = as_dict(data)
        user = User.parse(data.get("contact"))
        return cls(
            **{key: value for key, value in user.__dict__.items() if key != "raw"},
            profile_options=as_ids(data.get("profileOptions")),
            raw=data,
        )


@dataclass
class BotCommand:
    name: str
    description: str = ""
    bot_id: int = 0

    @classmethod
    def parse(cls, data: Any) -> "BotCommand":
        data = as_dict(data)
        return cls(
            name=as_str(data.get("name")),
            description=as_str(data.get("description")),
            bot_id=as_int(data.get("botId")),
        )


@dataclass
class BotInfo:
    user: User
    commands: List[BotCommand] = field(default_factory=list)
    start_text: str = ""
    start_elements: List[Element] = field(default_factory=list)
    start_media: Optional[Attachment] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def parse(cls, data: Any) -> "BotInfo":
        data = as_dict(data)
        start = as_dict(data.get("startMessage"))
        text = as_dict(start.get("text"))
        media = start.get("media")
        return cls(
            user=User.parse(data.get("contact")),
            commands=[BotCommand.parse(command) for command in as_list(data.get("commands"))],
            start_text=as_str(text.get("text")),
            start_elements=[Element.parse(element) for element in as_list(text.get("elements"))],
            start_media=Attachment.parse(media) if isinstance(media, dict) else None,
            raw=data,
        )


@dataclass
class BotLink:
    bot_id: int
    start_param: Optional[str] = None


@dataclass
class Organization:
    id: int
    name: str = ""
    description: Optional[str] = None
    icon_url: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def parse(cls, data: Any) -> "Organization":
        data = as_dict(data)
        return cls(
            id=as_int(data.get("id")),
            name=as_str(data.get("name")),
            description=as_optional_str(data.get("description")),
            icon_url=as_optional_str(data.get("iconUrl")),
            raw=data,
        )
