from dataclasses import dataclass
from typing import Optional, Dict, List, Any

from .enums import MessageStatus


@dataclass
class Me:
    id: int
    first_name: str
    last_name: str
    name: str
    name_type: str
    phone: int
    account_status: int
    update_time: Optional[int] = None
    options: List[str] = None
    profile_options: List[str] = None
    video_chat_history: bool = False
    chat_marker: int = 0
    time: Optional[int] = None
    presence: Dict[str, Any] = None
    config: Dict[str, Any] = None


@dataclass
class Contact:
    id: int
    first_name: str
    last_name: str
    account_status: int
    update_time: Optional[int] = None
    options: List[str] = None
    base_url: Optional[str] = None
    base_raw_url: Optional[str] = None
    photo_id: Optional[int] = None
    link: Optional[str] = None
    gender: Optional[int] = None
    description: Optional[str] = None
    web_app: Optional[str] = None


@dataclass
class Attachment:
    _type: str


@dataclass
class ControlAttachment(Attachment):
    event: str
    userIds: Optional[List[int]] = None
    userId: Optional[int] = None


@dataclass
class PhotoAttachment(Attachment):
    preview_data: Optional[str]
    base_url: str
    photo_token: str
    photo_id: int
    width: int
    height: int


@dataclass
class VideoAttachment(Attachment):
    video_id: int
    token: str
    video_type: int
    thumbnail: str
    preview_data: Optional[str]
    duration: Optional[int]
    width: Optional[int]
    height: Optional[int]


@dataclass
class FileAttachment(Attachment):
    file_name: str
    file_size: int
    file_id: int
    token: str
    mime_type: Optional[str] = None


@dataclass
class Channel:
    id: int
    name: str
    link: Optional[str] = None
    access_type: Optional[str] = None
    icon_url: Optional[str] = None


@dataclass
class ForwardedMessage:
    id: int
    text: str
    sender_id: Optional[int] = None
    channel: Optional[Channel] = None
    formatted_html_text: Optional[str] = None
    time: Optional[int] = None
    type: Optional[str] = None
    status: MessageStatus = MessageStatus.NORMAL
    attaches: Optional[List[Attachment]] = None
    link: Optional[Dict[str, Any]] = None
    elements: Optional[List[Dict[str, Any]]] = None
    cid: Optional[int] = None


@dataclass
class Message:
    id: int
    chat_id: int
    sender_id: int
    text: str
    formatted_html_text: Optional[str] = None
    time: Optional[int] = None
    update_time: Optional[int] = None
    type: Optional[str] = None
    status: MessageStatus = MessageStatus.NORMAL
    attaches: Optional[List[Attachment]] = None
    link: Optional[Dict[str, Any]] = None
    reaction_info: Optional[Dict[str, Any]] = None
    elements: Optional[List[Dict[str, Any]]] = None
    cid: Optional[int] = None
    forwarded_message: Optional[ForwardedMessage] = None


@dataclass
class Chat:
    id: int
    title: str
    type: str
    status: str
    participants: Dict[int, int]
    last_message: Optional[Message] = None
    created: Optional[int] = None
    modified: Optional[int] = None
    join_time: Optional[int] = None
    owner: Optional[int] = None


@dataclass
class Folder:
    id: int
    title: str
    include: List[int]
    filters: List[int]
    options: List[str]
    update_time: int
    source_id: int
