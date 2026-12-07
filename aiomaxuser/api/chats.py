from __future__ import annotations

from typing import TYPE_CHECKING, Iterable, List, Optional

from ..enums import Opcode
from ..transport import Int64
from ..types import Chat

if TYPE_CHECKING:
    from ..client import Client


class ChatsMixin:
    async def get_chats(self: "Client", chat_ids: Iterable[int]) -> List[Chat]:
        payload = await self._request(Opcode.GET_CHATS, {"chatIds": [Int64(chat_id) for chat_id in chat_ids]})
        chats = [Chat.parse(data) for data in payload.get("chats") or []]
        for chat in chats:
            self.chats[chat.id] = chat
        return chats

    async def get_chat(self: "Client", chat_id: int, refresh: bool = False) -> Optional[Chat]:
        if not refresh and chat_id in self.chats:
            return self.chats[chat_id]
        chats = await self.get_chats([chat_id])
        return chats[0] if chats else None

    async def open_chat(self: "Client", chat_id: int) -> None:
        await self._send(Opcode.SUBSCRIBE_CHAT, {"chatId": Int64(chat_id), "subscribe": True})

    async def close_chat(self: "Client", chat_id: int) -> None:
        await self._send(Opcode.SUBSCRIBE_CHAT, {"chatId": Int64(chat_id), "subscribe": False})
