from __future__ import annotations

import time
from typing import TYPE_CHECKING, List, Optional

from ..enums import Opcode
from ..transport import Int64
from ..types import Message

if TYPE_CHECKING:
    from ..client import Client


class MessagesMixin:
    async def get_history(
        self: "Client",
        chat_id: int,
        limit: int = 30,
        before: Optional[int] = None,
        after: int = 0,
    ) -> List[Message]:
        payload = await self._request(
            Opcode.GET_MESSAGES,
            {
                "chatId": Int64(chat_id),
                "from": before if before is not None else self.server_time,
                "forward": after,
                "backward": limit,
                "getMessages": True,
            },
        )
        messages = [Message.parse(data, chat_id) for data in payload.get("messages") or []]
        return sorted(messages, key=lambda message: (message.time, message.id))

    async def get_message(self: "Client", chat_id: int, message_id: int, time_hint: int) -> Optional[Message]:
        messages = await self.get_history(chat_id, limit=1, before=time_hint, after=1)
        return next((message for message in messages if message.id == message_id), None)
