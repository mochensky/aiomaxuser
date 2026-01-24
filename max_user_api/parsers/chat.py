from typing import List

from .message import parse_message
from ..models import Chat


def parse_chat(chat_data: dict) -> Chat:
    last_message_data = chat_data.get("lastMessage")
    last_message = parse_message(last_message_data, chat_data.get("id")) if last_message_data else None

    return Chat(
        id=chat_data.get("id"),
        title=chat_data.get("title", ""),
        type=chat_data.get("type"),
        status=chat_data.get("status"),
        participants=chat_data.get("participants", {}),
        last_message=last_message,
        created=chat_data.get("created"),
        modified=chat_data.get("modified"),
        join_time=chat_data.get("joinTime"),
        owner=chat_data.get("owner")
    )


def parse_chats(chats_data: List[dict]) -> List[Chat]:
    return [parse_chat(chat_data) for chat_data in chats_data]
