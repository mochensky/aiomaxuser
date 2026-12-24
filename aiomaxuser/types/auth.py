from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional

from ._utils import as_dict, as_int, as_optional_int, as_optional_str, as_str, to_datetime


@dataclass
class Credentials:
    token: str = field(repr=False)
    device_id: str = field(repr=False)


@dataclass
class QrCode:
    link: str = field(repr=False)
    track_id: str = field(repr=False)
    ttl: float = 0.0
    polling_interval: float = 5.0

    @classmethod
    def parse(cls, data: Any) -> "QrCode":
        data = as_dict(data)
        return cls(
            link=as_str(data.get("qrLink")),
            track_id=as_str(data.get("trackId")),
            ttl=as_int(data.get("ttl")) / 1000,
            polling_interval=as_int(data.get("pollingInterval")) / 1000,
        )


@dataclass
class SentCode:
    token: str = field(repr=False)
    length: int = 0
    resend_delay: float = 0.0
    attempts_left: Optional[int] = None
    call_track_id: Optional[str] = field(default=None, repr=False)
    polling_interval: float = 5.0

    @property
    def by_call(self) -> bool:
        return self.call_track_id is not None

    @classmethod
    def parse(cls, data: Any) -> "SentCode":
        data = as_dict(data)
        call = as_dict(data.get("callOutParams"))
        return cls(
            token=as_str(data.get("token")),
            length=as_int(data.get("codeLength")),
            resend_delay=as_int(data.get("altActionDuration")) / 1000,
            attempts_left=as_optional_int(data.get("requestCountLeft")),
            call_track_id=as_optional_str(call.get("trackId")),
            polling_interval=as_int(call.get("pollingInterval")) / 1000,
        )


@dataclass
class PasswordChallenge:
    track_id: str = field(repr=False)
    hint: Optional[str] = None
    email: Optional[str] = None

    @classmethod
    def parse(cls, data: Any) -> "PasswordChallenge":
        data = as_dict(data)
        return cls(
            track_id=as_str(data.get("trackId")),
            hint=as_optional_str(data.get("hint")),
            email=as_optional_str(data.get("email")),
        )


@dataclass
class TwoFactor:
    enabled: bool = False
    hint: Optional[str] = None
    email: Optional[str] = None

    @classmethod
    def parse(cls, data: Any) -> "TwoFactor":
        data = as_dict(data)
        return cls(
            enabled=bool(data.get("enabled")),
            hint=as_optional_str(data.get("hint")),
            email=as_optional_str(data.get("email")),
        )


@dataclass
class Session:
    client: str
    info: Optional[str] = None
    location: Optional[str] = None
    time: int = 0
    is_current: bool = False
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def date(self) -> Optional[datetime]:
        return to_datetime(self.time)

    @classmethod
    def parse(cls, data: Any) -> "Session":
        data = as_dict(data)
        return cls(
            client=as_str(data.get("client")),
            info=as_optional_str(data.get("info")),
            location=as_optional_str(data.get("location")),
            time=as_int(data.get("time")),
            is_current=bool(data.get("current")),
            raw=data,
        )
