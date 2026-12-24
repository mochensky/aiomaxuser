from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncIterator, Dict, Iterable, List, Optional

from ..enums import AdminPermission, ChatType, MemberType, Opcode
from ..transport import Int64
from ..types import Chat, ChatMember, ChatReactions, InviteLink

if TYPE_CHECKING:
    from ..client import Client
    from .media import FileInput


class GroupsMixin:
    async def _send_control(self: "Client", chat_id: Optional[int], control: Dict[str, Any]) -> Dict[str, Any]:
        request: Dict[str, Any] = {}
        if chat_id is not None:
            request["chatId"] = Int64(chat_id)
        request["message"] = {"cid": Int64(self._next_cid()), "attaches": [{"_type": "CONTROL", **control}]}
        request["notify"] = True
        return await self._request(Opcode.SEND_MESSAGE, request)

    async def _create_chat(self: "Client", chat_type: ChatType, title: str, user_ids: Iterable[int]) -> Chat:
        payload = await self._send_control(
            None,
            {"event": "new", "chatType": chat_type.value, "title": title, "userIds": [Int64(user_id) for user_id in user_ids]},
        )
        return self._chat_from_response(payload)

    async def create_group(self: "Client", title: str, user_ids: Iterable[int] = ()) -> Chat:
        return await self._create_chat(ChatType.CHAT, title, user_ids)

    async def create_channel(self: "Client", title: str) -> Chat:
        return await self._create_chat(ChatType.CHANNEL, title, ())

    async def set_chat_title(self: "Client", chat_id: int, title: str) -> Chat:
        return await self._update_chat(chat_id, theme=title)

    async def set_chat_photo(self: "Client", chat_id: int, photo: "FileInput") -> Chat:
        uploaded = await self.upload_photo(photo)
        return await self._update_chat(chat_id, photoToken=uploaded.token)

    async def _update_chat(self: "Client", chat_id: int, **fields: Any) -> Chat:
        payload = await self._request(Opcode.UPDATE_CHAT, {"chatId": Int64(chat_id), **fields})
        return await self._updated_chat(payload, chat_id)

    async def set_chat_description(self: "Client", chat_id: int, description: str) -> Chat:
        return await self._update_chat(chat_id, description=description)

    async def set_chat_options(self: "Client", chat_id: int, **options: bool) -> Chat:
        return await self._update_chat(chat_id, options=options)

    async def set_chat_link(self: "Client", chat_id: int, link: str) -> Chat:
        return await self._update_chat(chat_id, access="PUBLIC", link=link)

    async def remove_chat_link(self: "Client", chat_id: int) -> Chat:
        return await self._update_chat(chat_id, access="PRIVATE", removeLink=True, revokePrivateLink=True)

    async def revoke_private_link(self: "Client", chat_id: int) -> Chat:
        return await self._update_chat(chat_id, revokePrivateLink=True)

    async def transfer_ownership(self: "Client", chat_id: int, user_id: int) -> Chat:
        return await self._update_chat(chat_id, changeOwnerId=Int64(user_id))

    async def _get_members_page(
        self: "Client",
        chat_id: int,
        limit: int,
        marker: Any,
        member_type: MemberType,
        query: Optional[str],
    ) -> Dict[str, Any]:
        request: Dict[str, Any] = {"chatId": Int64(chat_id), "type": MemberType(member_type).value, "count": limit}
        if marker is not None:
            request["marker"] = Int64(marker)
        if query:
            request["query"] = query
        return await self._request(Opcode.GET_MEMBERS, request)

    async def get_members(
        self: "Client",
        chat_id: int,
        limit: int = 50,
        marker: Any = None,
        *,
        member_type: MemberType = MemberType.MEMBER,
        query: Optional[str] = None,
    ) -> List[ChatMember]:
        payload = await self._get_members_page(chat_id, limit, marker, member_type, query)
        return [ChatMember.parse(data) for data in payload.get("members") or []]

    async def iter_members(
        self: "Client",
        chat_id: int,
        *,
        member_type: MemberType = MemberType.MEMBER,
        query: Optional[str] = None,
        page_size: int = 100,
    ) -> AsyncIterator[ChatMember]:
        marker = None
        while True:
            payload = await self._get_members_page(chat_id, page_size, marker, member_type, query)
            members = payload.get("members") or []
            for data in members:
                yield ChatMember.parse(data)
            next_marker = payload.get("marker")
            if not members or not next_marker or next_marker == marker:
                return
            marker = next_marker

    async def _update_members(
        self: "Client",
        chat_id: int,
        user_ids: Iterable[int],
        member_type: MemberType,
        operation: str,
        **fields: Any,
    ) -> Chat:
        payload = await self._request(
            Opcode.UPDATE_MEMBERS,
            {
                "chatId": Int64(chat_id),
                "userIds": [Int64(user_id) for user_id in user_ids],
                "type": member_type.value,
                "operation": operation,
                **fields,
            },
        )
        return await self._updated_chat(payload, chat_id)

    async def set_admin(
        self: "Client",
        chat_id: int,
        user_id: int,
        permissions: Optional[AdminPermission] = None,
    ) -> Chat:
        if permissions is None:
            chat = await self.get_chat(chat_id)
            is_channel = chat is not None and chat.type == ChatType.CHANNEL
            permissions = AdminPermission.CHANNEL_DEFAULT if is_channel else AdminPermission.GROUP_DEFAULT
        return await self._update_members(chat_id, [user_id], MemberType.ADMIN, "add", permissions=int(permissions))

    async def remove_admin(self: "Client", chat_id: int, user_id: int) -> Chat:
        return await self._update_members(chat_id, [user_id], MemberType.ADMIN, "remove")

    async def block_members(self: "Client", chat_id: int, user_ids: Iterable[int]) -> Chat:
        return await self._update_members(chat_id, user_ids, MemberType.BLOCKED, "add")

    async def unblock_members(self: "Client", chat_id: int, user_ids: Iterable[int]) -> Chat:
        return await self._update_members(chat_id, user_ids, MemberType.BLOCKED, "remove")

    async def accept_join_requests(
        self: "Client",
        chat_id: int,
        user_ids: Iterable[int],
        show_history: bool = True,
    ) -> Chat:
        return await self._update_members(chat_id, user_ids, MemberType.JOIN_REQUEST, "add", showHistory=show_history)

    async def decline_join_requests(self: "Client", chat_id: int, user_ids: Iterable[int]) -> Chat:
        return await self._update_members(chat_id, user_ids, MemberType.JOIN_REQUEST, "remove")

    async def add_members(self: "Client", chat_id: int, user_ids: Iterable[int], show_history: bool = True) -> Chat:
        payload = await self._request(
            Opcode.UPDATE_MEMBERS,
            {
                "chatId": Int64(chat_id),
                "userIds": [Int64(user_id) for user_id in user_ids],
                "showHistory": show_history,
                "operation": "add",
            },
        )
        return await self._updated_chat(payload, chat_id)

    async def remove_members(
        self: "Client",
        chat_id: int,
        user_ids: Iterable[int],
        delete_messages: bool = False,
    ) -> Chat:
        payload = await self._request(
            Opcode.UPDATE_MEMBERS,
            {
                "chatId": Int64(chat_id),
                "userIds": [Int64(user_id) for user_id in user_ids],
                "operation": "remove",
                "cleanMsgPeriod": -1 if delete_messages else 0,
            },
        )
        return await self._updated_chat(payload, chat_id)

    async def leave_chat(self: "Client", chat_id: int) -> None:
        await self._request(Opcode.LEAVE_CHAT, {"chatId": Int64(chat_id)})
        self.chats.pop(chat_id, None)

    async def delete_chat(self: "Client", chat_id: int, for_everyone: bool = False) -> None:
        await self._request(
            Opcode.DELETE_CHAT,
            {"chatId": Int64(chat_id), "lastEventTime": self.server_time, "forAll": for_everyone},
        )
        self.chats.pop(chat_id, None)

    async def clear_history(self: "Client", chat_id: int, for_everyone: bool = False) -> None:
        await self._request(
            Opcode.CLEAR_HISTORY,
            {"chatId": Int64(chat_id), "forAll": for_everyone, "lastEventTime": self.server_time},
        )

    async def get_invite_links(self: "Client", chat_id: int) -> List[InviteLink]:
        payload = await self._request(Opcode.GET_INVITE_LINKS, {"chatId": await self._typed_id(chat_id)})
        return [InviteLink.parse(data) for data in payload.get("links") or []]

    async def create_invite_link(self: "Client", chat_id: int, title: Optional[str] = None) -> InviteLink:
        request: Dict[str, Any] = {"chatId": await self._typed_id(chat_id)}
        if title:
            request["title"] = title
        payload = await self._request(Opcode.CREATE_INVITE_LINK, request)
        return InviteLink.parse(payload.get("link"))

    async def delete_invite_links(self: "Client", chat_id: int, link_ids: Iterable[int]) -> None:
        await self._request(
            Opcode.DELETE_INVITE_LINKS,
            {"chatId": await self._typed_id(chat_id), "linkIds": [Int64(link_id) for link_id in link_ids]},
        )

    async def get_chat_reactions(self: "Client", chat_id: int) -> ChatReactions:
        payload = await self._request(Opcode.GET_CHAT_REACTIONS, {"chatIds": [Int64(chat_id)]})
        settings = payload.get("chatReactionsSettings") or []
        return ChatReactions.parse(settings[0]) if settings else ChatReactions()

    async def set_chat_reactions(
        self: "Client",
        chat_id: int,
        enabled: bool = True,
        *,
        limit: Optional[int] = None,
        reactions: Optional[Iterable[str]] = None,
        included: bool = True,
    ) -> ChatReactions:
        request: Dict[str, Any] = {"chatId": Int64(chat_id), "value": enabled}
        if limit is not None:
            request["count"] = limit
        if reactions is not None:
            request["reactionIds"] = list(reactions)
            request["included"] = included
        payload = await self._request(Opcode.UPDATE_CHAT_REACTIONS, request)
        return ChatReactions.parse(payload.get("chatReactionsSettings"))
