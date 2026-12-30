from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncIterator, Dict, Iterable, List, Optional

from ..enums import Opcode
from ..transport import Int64
from ..types import ReactionUser, Reactions

if TYPE_CHECKING:
    from ..client import Client


class ReactionsMixin:
    async def add_reaction(
        self: "Client",
        chat_id: int,
        message_id: int,
        reaction: str,
        *,
        post_id: Optional[int] = None,
    ) -> Reactions:
        request: Dict[str, Any] = {
            "chatId": Int64(chat_id),
            "messageId": Int64(message_id),
            "reaction": {"reactionType": "EMOJI", "id": reaction},
        }
        if post_id is not None:
            request["postId"] = Int64(post_id)
        payload = await self._request(Opcode.ADD_REACTION, request)
        return Reactions.parse(payload.get("reactionInfo"))

    async def remove_reaction(
        self: "Client",
        chat_id: int,
        message_id: int,
        *,
        post_id: Optional[int] = None,
    ) -> Reactions:
        request: Dict[str, Any] = {"chatId": Int64(chat_id), "messageId": Int64(message_id)}
        if post_id is not None:
            request["postId"] = Int64(post_id)
        payload = await self._request(Opcode.REMOVE_REACTION, request)
        return Reactions.parse(payload.get("reactionInfo"))

    async def get_reactions(
        self: "Client",
        chat_id: int,
        message_ids: Iterable[int],
        *,
        post_id: Optional[int] = None,
    ) -> Dict[int, Reactions]:
        request: Dict[str, Any] = {
            "chatId": Int64(chat_id),
            "messageIds": [Int64(message_id) for message_id in message_ids],
        }
        if post_id is not None:
            request["postId"] = Int64(post_id)
        payload = await self._request(Opcode.GET_REACTIONS, request)
        reactions = payload.get("messagesReactions")
        if not isinstance(reactions, dict):
            return {}
        return {int(message_id): Reactions.parse(data) for message_id, data in reactions.items()}

    async def get_reaction_users(
        self: "Client",
        chat_id: int,
        message_id: int,
        limit: int = 100,
        reaction: Optional[str] = None,
    ) -> List[ReactionUser]:
        request: Dict[str, Any] = {"chatId": Int64(chat_id), "messageId": Int64(message_id), "count": limit}
        if reaction:
            request["reaction"] = reaction
        payload = await self._request(Opcode.GET_REACTION_USERS, request)
        return [ReactionUser.parse(data) for data in payload.get("reactions") or []]

    async def iter_reaction_users(
        self: "Client",
        chat_id: int,
        message_id: int,
        *,
        reaction: Optional[str] = None,
        page_size: int = 100,
    ) -> AsyncIterator[ReactionUser]:
        request: Dict[str, Any] = {"chatId": Int64(chat_id), "messageId": Int64(message_id), "count": page_size}
        if reaction:
            request["reaction"] = reaction
        async for data in self._iter_pages(Opcode.GET_REACTION_USERS, request, "reactions", int64_marker=True):
            yield ReactionUser.parse(data)

    async def read_reactions(self: "Client", chat_id: int, message_id: int) -> None:
        await self._request(
            Opcode.CHAT_MARK,
            {"type": "READ_REACTION", "chatId": Int64(chat_id), "messageId": Int64(message_id)},
        )
