from .client import Client
from .config import Config, UserAgent
from .formatting import parse_html, to_html
from .enums import AttachmentType, ChatType, ElementType, MessageStatus, PresenceStatus, TypingAction
from .errors import (
    ConnectionClosedError,
    InvalidResponseError,
    MaxUserApiError,
    RequestTimeoutError,
    ServerError,
    SessionExpiredError,
    UploadError,
)
from .types import (
    Attachment,
    AudioAttachment,
    Chat,
    ControlAttachment,
    Element,
    FileAttachment,
    Message,
    MessageLink,
    PhotoAttachment,
    Presence,
    Profile,
    StickerAttachment,
    User,
    VideoAttachment,
)

__version__ = "0.1.0"

__all__ = [
    "Attachment",
    "AttachmentType",
    "AudioAttachment",
    "Chat",
    "ChatType",
    "Client",
    "Config",
    "ConnectionClosedError",
    "ControlAttachment",
    "Element",
    "ElementType",
    "FileAttachment",
    "InvalidResponseError",
    "MaxUserApiError",
    "Message",
    "MessageLink",
    "MessageStatus",
    "PhotoAttachment",
    "Presence",
    "PresenceStatus",
    "Profile",
    "RequestTimeoutError",
    "ServerError",
    "SessionExpiredError",
    "StickerAttachment",
    "TypingAction",
    "UploadError",
    "User",
    "UserAgent",
    "VideoAttachment",
    "parse_html",
    "to_html",
]
