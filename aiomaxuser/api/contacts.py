from __future__ import annotations

from typing import TYPE_CHECKING, Iterable, List, Optional

from ..enums import Opcode
from ..transport import Int64
from ..types import User

if TYPE_CHECKING:
    from ..client import Client


class ContactsMixin:
    async def get_users(self: "Client", user_ids: Iterable[int]) -> List[User]:
        payload = await self._request(Opcode.GET_CONTACTS, {"contactIds": [Int64(user_id) for user_id in user_ids]})
        return [User.parse(data) for data in payload.get("contacts") or []]

    async def get_user(self: "Client", user_id: int) -> Optional[User]:
        users = await self.get_users([user_id])
        return users[0] if users else None
