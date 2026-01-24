from typing import Dict, Any, List

from .payloads import init_payload, authenticate_payload, get_contacts_payload, get_chat_messages_payload, \
    subscribe_to_chat_payload, \
    ping_payload, get_folders_payload, get_video_link_payload, get_file_link_payload
from ..config import Config
from ..enums import Opcode
from ..enums import WebSocketPayload


class RequestBuilder:
    def __init__(self, config: Config):
        self.config = config
        self.version = 11
        self.seq = 0

    def _build_base_request(self, opcode: Opcode, payload: Dict[str, Any]) -> WebSocketPayload:
        request = {
            "ver": self.version,
            "cmd": 0,
            "seq": self.seq,
            "opcode": opcode.value,
            "payload": payload
        }
        self.increment_seq()
        return request

    def init(self) -> WebSocketPayload:
        return self._build_base_request(opcode=Opcode.INIT, payload=init_payload(self.config))

    def ping(self) -> WebSocketPayload:
        return self._build_base_request(opcode=Opcode.PING, payload=ping_payload(True))

    def authenticate(self, chats_count: int = 40) -> WebSocketPayload:
        return self._build_base_request(opcode=Opcode.AUTH, payload=authenticate_payload(self.config, chats_count))

    def get_contacts(self, contact_ids: List[int]) -> WebSocketPayload:
        return self._build_base_request(opcode=Opcode.GET_CONTACTS, payload=get_contacts_payload(contact_ids))

    def get_chat_messages(self, chat_id: int, from_time: int, forward: int, backward: int) -> WebSocketPayload:
        return self._build_base_request(opcode=Opcode.GET_MESSAGES,
                                        payload=get_chat_messages_payload(chat_id, from_time, forward, backward))

    def get_folders(self) -> WebSocketPayload:
        return self._build_base_request(opcode=Opcode.GET_FOLDERS, payload=get_folders_payload())

    def get_video_link(self, video_id: int, chat_id: int, message_id: int) -> WebSocketPayload:
        return self._build_base_request(opcode=Opcode.GET_VIDEO,
                                        payload=get_video_link_payload(video_id, chat_id, message_id))

    def get_file_link(self, file_id: int, chat_id: int, message_id: int) -> WebSocketPayload:
        return self._build_base_request(opcode=Opcode.GET_FILE,
                                        payload=get_file_link_payload(file_id, chat_id, message_id))

    def subscribe_to_chat(self, chat_id: int, subscribe: bool = True) -> WebSocketPayload:
        return self._build_base_request(opcode=Opcode.SUBSCRIBE_TO_CHAT,
                                        payload=subscribe_to_chat_payload(chat_id, subscribe))

    def increment_seq(self):
        self.seq += 1
