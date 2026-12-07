from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Iterable, List, Optional

from ..enums import Opcode
from ..transport import Int64
from ..types import Presence, User

if TYPE_CHECKING:
    from ..client import Client


class ContactsMixin:
    async def get_users(self: "Client", user_ids: Iterable[int]) -> List[User]:
        payload = await self._request(Opcode.GET_CONTACTS, {"contactIds": [Int64(user_id) for user_id in user_ids]})
        return [User.parse(data) for data in payload.get("contacts") or []]

    async def get_user(self: "Client", user_id: int) -> Optional[User]:
        users = await self.get_users([user_id])
        return users[0] if users else None

    async def get_presence(self: "Client", user_ids: Iterable[int]) -> Dict[int, Presence]:
        payload = await self._request(Opcode.GET_PRESENCE, {"contactIds": [Int64(user_id) for user_id in user_ids]})
        presence = payload.get("presence")
        if not isinstance(presence, dict):
            return {}
        return {int(user_id): Presence.parse(int(user_id), data) for user_id, data in presence.items()}
