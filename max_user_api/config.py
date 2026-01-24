from dataclasses import dataclass
from typing import Optional


@dataclass
class UserAgentConfig:
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:147.0) Gecko/20100101 Firefox/147.0"
    locale: str = "ru"
    device_locale: str = "ru"
    os_version: str = "Windows"
    device_name: str = "Firefox"
    app_version: str = "26.1.3"
    screen: str = "1920x1080 1.0x"
    timezone: str = "Europe/Moscow"


@dataclass
class Config:
    token: str
    device_id: str
    debug: bool
    auth_timeout: float = 15.0
    auto_reconnect: bool = True
    immediate_reconnect: bool = True
    reconnect_delay: float = 5.0
    max_reconnect_attempts: int = 3
    user_agent: Optional[UserAgentConfig] = None

    def __post_init__(self):
        if not self.user_agent:
            self.user_agent = UserAgentConfig()
