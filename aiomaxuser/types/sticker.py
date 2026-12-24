from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ._utils import as_dict, as_ids, as_int, as_list, as_optional_int, as_optional_str, as_str


@dataclass
class Sticker:
    id: int
    url: str = ""
    width: int = 0
    height: int = 0
    set_id: Optional[int] = None
    lottie_url: Optional[str] = None
    video_url: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def parse(cls, data: Any) -> "Sticker":
        data = as_dict(data)
        return cls(
            id=as_int(data.get("id")),
            url=as_str(data.get("url")),
            width=as_int(data.get("width")),
            height=as_int(data.get("height")),
            set_id=as_optional_int(data.get("setId")),
            lottie_url=as_optional_str(data.get("lottieUrl")),
            video_url=as_optional_str(data.get("videoUrl")),
            tags=[tag for tag in as_list(data.get("tags")) if isinstance(tag, str)],
            raw=data,
        )


@dataclass
class StickerSet:
    id: int
    name: str = ""
    link: str = ""
    icon_url: str = ""
    sticker_ids: List[int] = field(default_factory=list)
    author_id: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def parse(cls, data: Any) -> "StickerSet":
        data = as_dict(data)
        return cls(
            id=as_int(data.get("id")),
            name=as_str(data.get("name")),
            link=as_str(data.get("link")),
            icon_url=as_str(data.get("iconUrl")),
            sticker_ids=as_ids(data.get("stickers")),
            author_id=as_optional_int(data.get("authorId")),
            raw=data,
        )


@dataclass
class StickerSection:
    id: str
    type: str = ""
    title: str = ""
    sticker_ids: List[int] = field(default_factory=list)
    set_ids: List[int] = field(default_factory=list)
    marker: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def parse(cls, data: Any) -> "StickerSection":
        data = as_dict(data)
        return cls(
            id=as_str(data.get("id")),
            type=as_str(data.get("type")),
            title=as_str(data.get("title")),
            sticker_ids=as_ids(data.get("stickers")),
            set_ids=as_ids(data.get("stickerSets")),
            marker=as_optional_int(data.get("marker")),
            raw=data,
        )


@dataclass
class StickerSearch:
    sticker_ids: List[int] = field(default_factory=list)
    set_ids: List[int] = field(default_factory=list)
    marker: Optional[int] = None

    @property
    def has_more(self) -> bool:
        return bool(self.marker)


@dataclass
class AnimatedEmoji:
    id: int
    emoji: str = ""
    set_id: Optional[int] = None
    icon_url: Optional[str] = None
    lottie_url: Optional[str] = None

    @classmethod
    def parse(cls, data: Any) -> "AnimatedEmoji":
        data = as_dict(data)
        return cls(
            id=as_int(data.get("id")),
            emoji=as_str(data.get("emoji")),
            set_id=as_optional_int(data.get("setId")),
            icon_url=as_optional_str(data.get("iconUrl")),
            lottie_url=as_optional_str(data.get("lottieUrl")),
        )
