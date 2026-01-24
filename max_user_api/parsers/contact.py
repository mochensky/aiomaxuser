from typing import List

from ..models import Contact


def parse_contact(contact_data: dict) -> Contact:
    names = contact_data.get("names", [])
    first_name = ""
    last_name = ""
    if names and isinstance(names, list) and len(names) > 0:
        first_name = names[0].get("firstName", "")
        last_name = names[0].get("lastName", "")

    return Contact(
        id=contact_data.get("id"),
        first_name=first_name,
        last_name=last_name,
        account_status=contact_data.get("accountStatus"),
        update_time=contact_data.get("updateTime"),
        options=contact_data.get("options", []),
        base_url=contact_data.get("baseUrl"),
        base_raw_url=contact_data.get("baseRawUrl"),
        photo_id=contact_data.get("photoId"),
        link=contact_data.get("link"),
        gender=contact_data.get("gender"),
        description=contact_data.get("description"),
        web_app=contact_data.get("webApp")
    )


def parse_contacts(contacts_data: List[dict]) -> List[Contact]:
    return [parse_contact(contact_data) for contact_data in contacts_data]
