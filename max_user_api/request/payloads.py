from typing import Dict, Any, List

from ..config import Config


def init_payload(config: Config) -> Dict[str, Any]:
    return {
        "userAgent": {
            "deviceType": "WEB",
            "locale": config.user_agent.locale,
            "deviceLocale": config.user_agent.device_locale,
            "osVersion": config.user_agent.os_version,
            "deviceName": config.user_agent.device_name,
            "headerUserAgent": config.user_agent.user_agent,
            "appVersion": config.user_agent.app_version,
            "screen": config.user_agent.screen,
            "timezone": config.user_agent.timezone
        },
        "deviceId": config.device_id
    }


def authenticate_payload(config: Config, chats_count: int = 40) -> Dict[str, Any]:
    return {
        "interactive": True,
        "token": config.token,
        "chatsCount": chats_count,
        "chatsSync": 0,
        "contactsSync": 0,
        "presenceSync": 0,
        "draftsSync": 0
    }


def ping_payload(interactive: bool) -> Dict[str, Any]:
    return {
        "interactive": interactive
    }


def get_contacts_payload(contact_ids: List[int]) -> Dict[str, Any]:
    return {"contactIds": contact_ids}


def get_chat_messages_payload(chat_id: int, from_time: int, forward: int, backward: int) -> Dict[str, Any]:
    return {
        "chatId": chat_id,
        "from": from_time,
        "forward": forward,
        "backward": backward,
        "getMessages": True
    }


def get_folders_payload() -> Dict[str, Any]:
    return {
        "folderSync": 0
    }


def get_video_link_payload(video_id: int, chat_id: int, message_id: int) -> Dict[str, Any]:
    return {
        "videoId": video_id,
        "chatId": chat_id,
        "messageId": message_id
    }


def get_file_link_payload(file_id: int, chat_id: int, message_id: int) -> Dict[str, Any]:
    return {
        "fileId": file_id,
        "chatId": chat_id,
        "messageId": message_id
    }


def subscribe_to_chat_payload(chat_id: int, subscribe: bool = True) -> Dict[str, Any]:
    return {
        "chatId": chat_id,
        "subscribe": subscribe
    }
