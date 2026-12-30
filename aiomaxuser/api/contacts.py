from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional, Union

from ..enums import Opcode
from ..transport import Int64
from ..types import Organization, Presence, Profile, User

if TYPE_CHECKING:
    from ..client import Client
    from .media import FileInput


class ContactsMixin:
    async def get_users(self: "Client", user_ids: Iterable[int]) -> List[User]:
        payload = await self._request(Opcode.GET_CONTACTS, {"contactIds": [Int64(user_id) for user_id in user_ids]})
        users = [User.parse(data) for data in payload.get("contacts") or []]
        for user in users:
            self.users[user.id] = user
        return users

    async def get_blocked_users(self: "Client", limit: int = 100, offset: int = 0) -> List[User]:
        payload = await self._request(
            Opcode.GET_CONTACTS_BY_STATUS,
            {"status": "BLOCKED", "count": limit, "from": offset},
        )
        return [User.parse(data) for data in payload.get("contacts") or []]

    async def get_user_photos(self: "Client", user_id: int, limit: int = 50, offset: int = 0) -> List[str]:
        payload = await self._request(
            Opcode.GET_CONTACT_PHOTOS,
            {"contactId": Int64(user_id), "from": offset, "count": limit},
        )
        return [url for url in payload.get("urls") or [] if isinstance(url, str)]

    async def get_user(self: "Client", user_id: int) -> Optional[User]:
        users = await self.get_users([user_id])
        return users[0] if users else None

    async def get_presence(self: "Client", user_ids: Iterable[int]) -> Dict[int, Presence]:
        payload = await self._request(Opcode.GET_PRESENCE, {"contactIds": [Int64(user_id) for user_id in user_ids]})
        presence = payload.get("presence")
        if not isinstance(presence, dict):
            return {}
        return {int(user_id): Presence.parse(int(user_id), data) for user_id, data in presence.items()}

    async def find_user_by_phone(self: "Client", phone: Union[str, int]) -> Optional[User]:
        payload = await self._request(Opcode.FIND_BY_PHONE, {"phone": str(phone)})
        contact = payload.get("contact")
        return User.parse(contact) if isinstance(contact, dict) else None

    async def _update_contact(self: "Client", user_id: int, action: str, **fields: Any) -> Dict[str, Any]:
        payload = await self._request(Opcode.UPDATE_CONTACT, {"contactId": Int64(user_id), "action": action, **fields})
        if isinstance(payload.get("contact"), dict):
            user = User.parse(payload["contact"])
            self.users[user.id] = user
        return payload

    async def add_contact_by_phone(
        self: "Client",
        phone: Union[str, int],
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
    ) -> User:
        request: Dict[str, Any] = {"phone": str(phone)}
        if first_name:
            request["firstName"] = first_name
        if last_name:
            request["lastName"] = last_name
        payload = await self._request(Opcode.ADD_CONTACT_BY_PHONE, request)
        user = User.parse(payload.get("contact"))
        self.users[user.id] = user
        return user

    async def add_contact(self: "Client", user_id: int) -> User:
        payload = await self._update_contact(user_id, "ADD")
        return User.parse(payload.get("contact"))

    async def rename_contact(self: "Client", user_id: int, first_name: str, last_name: str = "") -> User:
        fields: Dict[str, Any] = {"firstName": first_name}
        if last_name:
            fields["lastName"] = last_name
        payload = await self._update_contact(user_id, "UPDATE", **fields)
        return User.parse(payload.get("contact"))

    async def remove_contact(self: "Client", user_id: int) -> None:
        await self._update_contact(user_id, "REMOVE")

    async def block_user(self: "Client", user_id: int) -> None:
        await self._update_contact(user_id, "BLOCK")

    async def unblock_user(self: "Client", user_id: int) -> None:
        await self._update_contact(user_id, "UNBLOCK")

    async def hide_stories(self: "Client", user_id: int) -> None:
        await self._update_contact(user_id, "HIDE_STORIES")

    async def show_stories(self: "Client", user_id: int) -> None:
        await self._update_contact(user_id, "SHOW_STORIES")

    async def get_organizations(self: "Client", organization_ids: Iterable[int]) -> List[Organization]:
        payload = await self._request(
            Opcode.GET_ORGANIZATIONS,
            {"organizationIds": [Int64(organization_id) for organization_id in organization_ids]},
        )
        return [Organization.parse(data) for data in payload.get("organizations") or []]

    async def update_profile(
        self: "Client",
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        description: Optional[str] = None,
        link: Optional[str] = None,
    ) -> Profile:
        me = self.me
        request: Dict[str, Any] = {
            "firstName": first_name if first_name is not None else (me.first_name if me else ""),
            "lastName": (last_name if last_name is not None else (me.last_name if me else "")) or None,
            "description": description if description is not None else (me.description if me else None),
        }
        if link is not None:
            request["link"] = link
        return await self._update_profile(request)

    async def _update_profile(self: "Client", request: Dict[str, Any]) -> Profile:
        payload = await self._request(Opcode.UPDATE_PROFILE, request)
        profile = Profile.parse(payload.get("profile"))
        self.me = profile
        return profile

    async def set_profile_photo(self: "Client", photo: "FileInput") -> Profile:
        uploaded = await self._upload_photo(photo, None, profile=True)
        me = self.me
        return await self._update_profile(
            {
                "firstName": me.first_name if me else "",
                "lastName": (me.last_name if me else "") or None,
                "description": me.description if me else None,
                "photoToken": uploaded.token,
                "avatarType": "USER_AVATAR",
            }
        )

    async def delete_profile_photo(self: "Client") -> None:
        if self.me is None or not self.me.photo_id:
            return
        payload = await self._request(Opcode.REMOVE_PROFILE_PHOTO, {"photoId": Int64(self.me.photo_id)})
        self.me = Profile.parse(payload.get("profile"))

    async def update_settings(self: "Client", **settings: Any) -> Dict[str, Any]:
        payload = await self._request(Opcode.UPDATE_SETTINGS, {"settings": {"user": settings}})
        self.settings.update(settings)
        self._update_settings(payload)
        return self.settings
