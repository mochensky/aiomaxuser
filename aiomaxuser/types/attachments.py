from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union

from ..enums import AttachmentType, PollSettings
from ..transport.protocol import Int64
from ._utils import as_dict, as_ids, as_int, as_list, as_optional_bytes, as_optional_int, as_optional_str, as_str

VIDEO_MESSAGE_TYPE = 1
VOTED_OPTION = 1


@dataclass
class Attachment:
    type: AttachmentType
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    def to_request(self) -> Optional[Dict[str, Any]]:
        return None

    @staticmethod
    def parse(data: Any) -> "Attachment":
        data = as_dict(data)
        attachment_type = AttachmentType(as_str(data.get("_type")).upper())
        parser = _PARSERS.get(attachment_type)
        if parser is None:
            return Attachment(type=attachment_type, raw=data)
        return parser(data)


def _parse_preview(data: Dict[str, Any]) -> Optional[Union[str, bytes]]:
    preview = data.get("previewData")
    return as_optional_bytes(preview) or as_optional_str(preview)


@dataclass
class PhotoAttachment(Attachment):
    photo_id: int = 0
    token: str = ""
    base_url: str = ""
    width: Optional[int] = None
    height: Optional[int] = None
    preview_data: Optional[Union[str, bytes]] = None
    thumbhash: Optional[bytes] = None
    is_gif: bool = False
    mp4_url: Optional[str] = None

    @property
    def url(self) -> str:
        return f"{self.base_url}&sig={self.token}" if self.base_url and self.token else self.base_url

    def to_request(self) -> Dict[str, Any]:
        return {"_type": "PHOTO", "photoToken": self.token}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PhotoAttachment":
        return cls(
            type=AttachmentType.PHOTO,
            raw=data,
            photo_id=as_int(data.get("photoId")),
            token=as_str(data.get("photoToken")),
            base_url=as_str(data.get("baseUrl")),
            width=as_optional_int(data.get("width")),
            height=as_optional_int(data.get("height")),
            preview_data=_parse_preview(data),
            thumbhash=as_optional_bytes(data.get("thumbhash")),
            is_gif=bool(data.get("gif")),
            mp4_url=as_optional_str(data.get("mp4Url")),
        )


@dataclass
class VideoAttachment(Attachment):
    video_id: int = 0
    token: str = ""
    duration: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    thumbnail: Optional[str] = None
    preview_data: Optional[Union[str, bytes]] = None
    thumbhash: Optional[bytes] = None
    is_message: bool = False
    wave: Optional[bytes] = None

    def to_request(self) -> Dict[str, Any]:
        request: Dict[str, Any] = {"_type": "VIDEO", "videoId": Int64(self.video_id), "token": self.token}
        if self.is_message:
            request["videoType"] = VIDEO_MESSAGE_TYPE
            request["duration"] = self.duration or 0
            if self.wave:
                request["wave"] = self.wave
            if self.thumbhash:
                request["thumbhash"] = self.thumbhash
        return request

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VideoAttachment":
        return cls(
            type=AttachmentType.VIDEO,
            raw=data,
            video_id=as_int(data.get("videoId")),
            token=as_str(data.get("token")),
            duration=as_optional_int(data.get("duration")),
            width=as_optional_int(data.get("width")),
            height=as_optional_int(data.get("height")),
            thumbnail=as_optional_str(data.get("thumbnail")),
            preview_data=_parse_preview(data),
            thumbhash=as_optional_bytes(data.get("thumbhash")),
            is_message=as_int(data.get("videoType")) == VIDEO_MESSAGE_TYPE,
            wave=as_optional_bytes(data.get("wave")),
        )


@dataclass
class FileAttachment(Attachment):
    file_id: int = 0
    name: str = ""
    size: Optional[int] = None
    token: str = ""
    preview: Optional[Attachment] = None

    def to_request(self) -> Dict[str, Any]:
        request: Dict[str, Any] = {"_type": "FILE", "fileId": Int64(self.file_id)}
        if self.token:
            request["token"] = self.token
        return request

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FileAttachment":
        preview = data.get("preview")
        return cls(
            type=AttachmentType.FILE,
            raw=data,
            file_id=as_int(data.get("fileId")),
            name=as_str(data.get("name")),
            size=as_optional_int(data.get("size")),
            token=as_str(data.get("token")),
            preview=Attachment.parse(preview) if isinstance(preview, dict) else None,
        )


@dataclass
class AudioAttachment(Attachment):
    audio_id: int = 0
    url: str = ""
    token: str = ""
    duration: Optional[int] = None
    transcription_status: Optional[str] = None
    wave: Optional[bytes] = None

    def to_request(self) -> Dict[str, Any]:
        request: Dict[str, Any] = {"_type": "AUDIO", "audioId": Int64(self.audio_id), "duration": self.duration or 0}
        if self.wave:
            request["wave"] = self.wave
        request["token"] = self.token
        return request

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioAttachment":
        return cls(
            type=AttachmentType.AUDIO,
            raw=data,
            audio_id=as_int(data.get("audioId")),
            url=as_str(data.get("url")),
            token=as_str(data.get("token")),
            duration=as_optional_int(data.get("duration")),
            transcription_status=as_optional_str(data.get("transcriptionStatus")),
            wave=as_optional_bytes(data.get("wave")),
        )


@dataclass
class StickerAttachment(Attachment):
    sticker_id: int = 0
    url: str = ""
    width: Optional[int] = None
    height: Optional[int] = None
    set_id: Optional[int] = None
    lottie_url: Optional[str] = None
    video_url: Optional[str] = None
    tags: List[str] = field(default_factory=list)

    def to_request(self) -> Dict[str, Any]:
        return {"_type": "STICKER", "stickerId": Int64(self.sticker_id)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StickerAttachment":
        return cls(
            type=AttachmentType.STICKER,
            raw=data,
            sticker_id=as_int(data.get("stickerId")),
            url=as_str(data.get("url")),
            width=as_optional_int(data.get("width")),
            height=as_optional_int(data.get("height")),
            set_id=as_optional_int(data.get("setId")),
            lottie_url=as_optional_str(data.get("lottieUrl")),
            video_url=as_optional_str(data.get("videoUrl")),
            tags=[tag for tag in as_list(data.get("tags")) if isinstance(tag, str)],
        )


@dataclass
class ControlAttachment(Attachment):
    event: str = ""
    user_id: Optional[int] = None
    user_ids: List[int] = field(default_factory=list)
    title: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ControlAttachment":
        return cls(
            type=AttachmentType.CONTROL,
            raw=data,
            event=as_str(data.get("event")),
            user_id=as_optional_int(data.get("userId")),
            user_ids=as_ids(data.get("userIds")),
            title=as_optional_str(data.get("title")),
        )


@dataclass
class ContactAttachment(Attachment):
    contact_id: Optional[int] = None
    first_name: str = ""
    last_name: str = ""
    phone: Optional[str] = None
    photo_url: Optional[str] = None
    vcard: Optional[str] = None

    def to_request(self) -> Dict[str, Any]:
        request: Dict[str, Any] = {"_type": "CONTACT"}
        if self.contact_id:
            request["contactId"] = Int64(self.contact_id)
        elif self.vcard:
            request["vcfBody"] = self.vcard
        return request

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ContactAttachment":
        return cls(
            type=AttachmentType.CONTACT,
            raw=data,
            contact_id=as_optional_int(data.get("contactId")),
            first_name=as_str(data.get("firstName")) or as_str(data.get("name")),
            last_name=as_str(data.get("lastName")),
            phone=as_optional_str(data.get("phone")),
            photo_url=as_optional_str(data.get("photoUrl")),
            vcard=as_optional_str(data.get("vcfBody")),
        )


@dataclass
class LocationAttachment(Attachment):
    latitude: float = 0.0
    longitude: float = 0.0
    zoom: Optional[float] = None
    live_period: Optional[int] = None

    def to_request(self) -> Dict[str, Any]:
        request: Dict[str, Any] = {
            "_type": "LOCATION",
            "latitude": float(self.latitude),
            "longitude": float(self.longitude),
        }
        if self.zoom is not None:
            request["zoom"] = self.zoom
        return request

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LocationAttachment":
        zoom = data.get("zoom")
        return cls(
            type=AttachmentType.LOCATION,
            raw=data,
            latitude=float(data.get("latitude") or 0),
            longitude=float(data.get("longitude") or 0),
            zoom=zoom if isinstance(zoom, (int, float)) else None,
            live_period=as_optional_int(data.get("livePeriod")),
        )


@dataclass
class LinkAttachment(Attachment):
    share_id: int = 0
    url: str = ""
    title: Optional[str] = None
    description: Optional[str] = None
    host: Optional[str] = None
    image: Optional[PhotoAttachment] = None

    def to_request(self) -> Dict[str, Any]:
        return {"_type": "SHARE", "shareId": Int64(self.share_id), "url": self.url}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LinkAttachment":
        image = data.get("image")
        return cls(
            type=AttachmentType.SHARE,
            raw=data,
            share_id=as_int(data.get("shareId")),
            url=as_str(data.get("url")),
            title=as_optional_str(data.get("title")),
            description=as_optional_str(data.get("description")),
            host=as_optional_str(data.get("host")),
            image=PhotoAttachment.from_dict(image) if isinstance(image, dict) else None,
        )


@dataclass
class PollAnswer:
    id: int
    text: str
    votes: int = 0
    percent: int = 0
    voted: bool = False


@dataclass
class PollVoter:
    user_id: int
    time: int = 0

    @classmethod
    def parse(cls, data: Any) -> "PollVoter":
        data = as_dict(data)
        return cls(user_id=as_int(data.get("userId")), time=as_int(data.get("timestamp")))


@dataclass
class PollAttachment(Attachment):
    poll_id: int = 0
    title: str = ""
    answers: List[PollAnswer] = field(default_factory=list)
    settings: PollSettings = PollSettings.NONE
    total: int = 0
    voter_ids: List[int] = field(default_factory=list)

    @property
    def is_closed(self) -> bool:
        return PollSettings.CLOSED in self.settings

    def to_request(self) -> Dict[str, Any]:
        request: Dict[str, Any] = {"_type": "POLL"}
        if self.poll_id:
            request["pollId"] = Int64(self.poll_id)
        request["title"] = self.title
        request["answers"] = [{"text": answer.text} for answer in self.answers]
        request["settings"] = int(self.settings)
        return request

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PollAttachment":
        state = as_dict(data.get("state"))
        results = {as_int(as_dict(item).get("answerId")): as_dict(item) for item in as_list(state.get("result"))}
        answers = []
        for item in as_list(data.get("answers")):
            answer = as_dict(item)
            answer_id = as_int(answer.get("answerId"))
            result = results.get(answer_id, {})
            answers.append(
                PollAnswer(
                    id=answer_id,
                    text=as_str(answer.get("text")),
                    votes=as_int(result.get("voteCount")),
                    percent=as_int(result.get("rate")),
                    voted=bool(as_int(result.get("options")) & VOTED_OPTION),
                )
            )
        return cls(
            type=AttachmentType.POLL,
            raw=data,
            poll_id=as_int(data.get("pollId")),
            title=as_str(data.get("title")),
            answers=answers,
            settings=PollSettings(as_int(data.get("settings"))),
            total=as_int(state.get("total")),
            voter_ids=as_ids(state.get("voterPreviewIds")),
        )


@dataclass
class Button:
    type: str
    text: str
    url: Optional[str] = None
    payload: Optional[str] = None
    web_app: Optional[str] = None
    contact_id: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def parse(cls, data: Any) -> "Button":
        data = as_dict(data)
        return cls(
            type=as_str(data.get("type")),
            text=as_str(data.get("text")),
            url=as_optional_str(data.get("url")),
            payload=as_optional_str(data.get("payload")),
            web_app=as_optional_str(data.get("webApp")),
            contact_id=as_optional_int(data.get("contactId")),
            raw=data,
        )


@dataclass
class KeyboardAttachment(Attachment):
    callback_id: str = ""
    buttons: List[List[Button]] = field(default_factory=list)

    def to_request(self) -> Dict[str, Any]:
        return {"_type": "INLINE_KEYBOARD", "buttons": [[button.raw for button in row] for row in self.buttons]}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KeyboardAttachment":
        rows = as_list(as_dict(data.get("keyboard")).get("buttons"))
        return cls(
            type=AttachmentType.KEYBOARD,
            raw=data,
            callback_id=as_str(data.get("callbackId")),
            buttons=[[Button.parse(button) for button in as_list(row)] for row in rows],
        )


@dataclass
class CallAttachment(Attachment):
    conversation_id: str = ""
    call_type: str = ""
    hangup_type: str = ""
    duration: int = 0
    join_link: Optional[str] = None
    user_ids: List[int] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CallAttachment":
        return cls(
            type=AttachmentType.CALL,
            raw=data,
            conversation_id=as_str(data.get("conversationId")),
            call_type=as_str(data.get("callType")),
            hangup_type=as_str(data.get("hangupType")),
            duration=as_int(data.get("duration")),
            join_link=as_optional_str(data.get("joinLink")),
            user_ids=as_ids(data.get("contactIds")),
        )


@dataclass
class StoryReplyAttachment(Attachment):
    story_id: int = 0
    owner_id: int = 0
    preview_url: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StoryReplyAttachment":
        return cls(
            type=AttachmentType.STORY_REPLY,
            raw=data,
            story_id=as_int(data.get("storyId")),
            owner_id=as_int(as_dict(data.get("owner")).get("ownerId")),
            preview_url=as_optional_str(data.get("previewUrl")),
        )


_PARSERS = {
    AttachmentType.PHOTO: PhotoAttachment.from_dict,
    AttachmentType.VIDEO: VideoAttachment.from_dict,
    AttachmentType.FILE: FileAttachment.from_dict,
    AttachmentType.AUDIO: AudioAttachment.from_dict,
    AttachmentType.STICKER: StickerAttachment.from_dict,
    AttachmentType.CONTROL: ControlAttachment.from_dict,
    AttachmentType.CONTACT: ContactAttachment.from_dict,
    AttachmentType.LOCATION: LocationAttachment.from_dict,
    AttachmentType.SHARE: LinkAttachment.from_dict,
    AttachmentType.POLL: PollAttachment.from_dict,
    AttachmentType.KEYBOARD: KeyboardAttachment.from_dict,
    AttachmentType.CALL: CallAttachment.from_dict,
    AttachmentType.STORY_REPLY: StoryReplyAttachment.from_dict,
}
