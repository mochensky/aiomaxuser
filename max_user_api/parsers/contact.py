from typing import List

from ..models import Contact


def parse_contact(contact_data: dict) -> Contact:
    return Contact(
        id=contact_data["id"],
        first_name=contact_data["names"][0]["firstName"],
        last_name=contact_data["names"][0].get("lastName", ""),
        account_status=contact_data["accountStatus"],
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
