from typing import Any, Dict

from ..models import Me


def parse_profile(payload: Dict[str, Any]) -> Me:
    profile_data = payload.get("profile", {})
    contact = profile_data.get("contact", {})
    names = contact.get("names", [])
    name_info = names[0] if names else {"firstName": "", "lastName": "", "name": "", "type": ""}

    return Me(
        id=contact.get("id", 0),
        first_name=name_info.get("firstName", ""),
        last_name=name_info.get("lastName", ""),
        name=name_info.get("name", ""),
        name_type=name_info.get("type", ""),
        phone=contact.get("phone", 0),
        account_status=contact.get("accountStatus", 0),
        update_time=contact.get("updateTime"),
        options=contact.get("options", []),
        profile_options=profile_data.get("profileOptions", []),
        video_chat_history=payload.get("videoChatHistory", False),
        chat_marker=payload.get("chatMarker", 0),
        time=payload.get("time"),
        presence=payload.get("presence", {}),
        config=payload.get("config", {})
    )
