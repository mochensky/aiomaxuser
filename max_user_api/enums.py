from enum import IntEnum
from typing import Dict, Any

WEBSOCKET_URL = "wss://ws-api.oneme.ru/websocket"

WebSocketPayload = Dict[str, Any]


class Opcode(IntEnum):
    PING = 1
    INIT = 6
    AUTH = 19
    GET_CONTACTS = 32
    GET_MESSAGES = 49
    SUBSCRIBE_TO_CHAT = 75
    GET_VIDEO = 83
    GET_FILE = 88
    ON_MESSAGE = 128
    GET_FOLDERS = 272


class MessageStatus(IntEnum):
    NORMAL = 0
    EDITED = 1
    REMOVED = 2


SUPPORTED_STYLES: Dict[str, tuple[str, ...]] = {
    "STRONG": ("b", None),
    "EMPHASIZED": ("i", None),
    "UNDERLINE": ("u", None),
    "STRIKETHROUGH": ("s", None),
    "CODE": ("code", None),
    "PRE": ("pre", None),
    "LINK": ("a", "url"),
}
