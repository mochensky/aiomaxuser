from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncIterator, Dict, Iterable, List, Optional

from ..enums import ChatMediaType, ChatType, Opcode, TypingAction
from ..errors import InvalidResponseError
from ..transport import Int64
from ..types import Attachment, Chat, ChatMedia, LinkAttachment, Message, PinnedState, ReadMark, ResolvedLink

if TYPE_CHECKING:
    from ..client import Client

TYPED_IDS = {ChatType.DIALOG: 0, ChatType.CHAT: 1, ChatType.CHANNEL: 2}
PIN = 0
UNPIN = 1
UNPIN_ALL = 2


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

    async def load_all_chats(self: "Client") -> List[Chat]:
        marker = self._chats_marker
        while marker:
            payload = await self._request(Opcode.GET_CHATS_LIST, {"marker": marker})
            chats = payload.get("chats") or []
            for data in chats:
                self._store_chat(data)
            next_marker = int(payload.get("marker") or 0)
            if not chats or next_marker == marker:
                break
            marker = next_marker
        self._chats_marker = 0
        self._all_chats_loaded = True
        return list(self.chats.values())

    async def _typed_id(self: "Client", chat_id: int) -> Dict[str, Any]:
        chat = await self.get_chat(chat_id)
        chat_type = chat.type if chat is not None else ChatType.CHAT
        return {"type": TYPED_IDS.get(chat_type, 1), "primaryId": Int64(chat_id)}

    async def _subscribe_chat(self: "Client", chat_id: int, post_id: Optional[int], subscribe: bool) -> None:
        request: Dict[str, Any] = {"chatId": Int64(chat_id), "subscribe": subscribe}
        if post_id is not None:
            request["postId"] = Int64(post_id)
        await self._send(Opcode.SUBSCRIBE_CHAT, request)

    async def open_chat(self: "Client", chat_id: int, post_id: Optional[int] = None) -> None:
        await self._subscribe_chat(chat_id, post_id, True)

    async def close_chat(self: "Client", chat_id: int, post_id: Optional[int] = None) -> None:
        await self._subscribe_chat(chat_id, post_id, False)

    async def _mark_chat(self: "Client", request: Dict[str, Any], chat_id: int, unread: bool) -> None:
        payload = await self._request(Opcode.CHAT_MARK, request)
        if self.me is not None and payload.get("mark") is not None:
            self._apply_read(
                ReadMark(
                    chat_id=chat_id,
                    user_id=self.me.id,
                    time=int(payload["mark"]),
                    unread_count=payload.get("unread"),
                    marked_unread=unread,
                )
            )

    async def mark_read(self: "Client", chat_id: int, message_id: int, time: int) -> None:
        await self._mark_chat(
            {"type": "READ_MESSAGE", "chatId": Int64(chat_id), "messageId": Int64(message_id), "mark": time},
            chat_id,
            False,
        )

    async def mark_unread(self: "Client", chat_id: int, time: int) -> None:
        await self._mark_chat(
            {"type": "SET_AS_UNREAD", "chatId": Int64(chat_id), "mark": time - 1},
            chat_id,
            True,
        )

    async def read_chat(self: "Client", chat_id: int) -> None:
        messages = await self.get_history(chat_id, limit=1)
        if not messages:
            return
        last = messages[-1]
        if self.me is not None and last.sender_id == self.me.id:
            return
        await self.mark_read(chat_id, last.id, last.time)

    async def send_typing(self: "Client", chat_id: int, action: TypingAction = TypingAction.TEXT) -> None:
        await self._send(Opcode.TYPING, {"chatId": Int64(chat_id), "type": TypingAction(action).value})

    def _chat_from_response(self: "Client", payload: Dict[str, Any]) -> Chat:
        chat = self._store_chat(payload.get("chat"))
        if chat is None:
            raise InvalidResponseError("no chat in response")
        return chat

    async def _updated_chat(self: "Client", payload: Dict[str, Any], chat_id: int) -> Chat:
        if payload.get("chat") is None:
            chat = await self.get_chat(chat_id, refresh=True)
            if chat is not None:
                return chat
        return self._chat_from_response(payload)

    async def pin_message(self: "Client", chat_id: int, message_id: int, notify: bool = False) -> Chat:
        payload = await self._request(
            Opcode.UPDATE_CHAT,
            {"chatId": Int64(chat_id), "notifyPin": notify, "pinMessageId": Int64(message_id)},
        )
        return await self._updated_chat(payload, chat_id)

    async def unpin_message(self: "Client", chat_id: int) -> Chat:
        payload = await self._request(
            Opcode.UPDATE_CHAT,
            {"chatId": Int64(chat_id), "notifyPin": False, "pinMessageId": Int64(0)},
        )
        return await self._updated_chat(payload, chat_id)

    async def hide_pinned_message(self: "Client", chat_id: int, hidden: bool = True) -> Chat:
        payload = await self._request(Opcode.SHOW_PINNED_MESSAGE, {"chatId": Int64(chat_id), "show": not hidden})
        return await self._updated_chat(payload, chat_id)

    async def _update_pins(
        self: "Client",
        chat_id: int,
        action: int,
        message_ids: Optional[Iterable[int]] = None,
        **fields: Any,
    ) -> PinnedState:
        request: Dict[str, Any] = {"chatId": await self._typed_id(chat_id), "action": action, **fields}
        if message_ids is not None:
            request["messageIds"] = [Int64(message_id) for message_id in message_ids]
        payload = await self._request(Opcode.UPDATE_PINNED_MESSAGES, request)
        return PinnedState.parse(payload.get("pinnedMessagesState"))

    async def pin_messages(
        self: "Client",
        chat_id: int,
        message_ids: Iterable[int],
        *,
        for_me: bool = False,
        notify: bool = False,
    ) -> PinnedState:
        return await self._update_pins(chat_id, PIN, message_ids, forMe=for_me, notify=notify)

    async def unpin_messages(self: "Client", chat_id: int, message_ids: Iterable[int]) -> PinnedState:
        return await self._update_pins(chat_id, UNPIN, message_ids)

    async def unpin_all_messages(self: "Client", chat_id: int) -> PinnedState:
        return await self._update_pins(chat_id, UNPIN_ALL)

    async def get_pinned_state(self: "Client", chat_id: int) -> PinnedState:
        payload = await self._request(Opcode.GET_PINNED_STATE, {"chatIds": [await self._typed_id(chat_id)]})
        states = payload.get("pinnedMessagesStates") or []
        return PinnedState.parse(states[0]) if states else PinnedState(chat_id=chat_id)

    async def get_pinned_messages(
        self: "Client",
        chat_id: int,
        limit: int = 30,
        before: Optional[int] = None,
    ) -> List[Message]:
        payload = await self._request(
            Opcode.GET_PINNED_MESSAGES,
            {
                "chatId": await self._typed_id(chat_id),
                "from": before if before is not None else self.server_time,
                "backward": limit,
            },
        )
        return [Message.parse(data, chat_id) for data in payload.get("pinnedMessages") or []]

    async def _set_dont_disturb(self: "Client", chat_id: int, until: int) -> None:
        await self._request(Opcode.UPDATE_SETTINGS, {"settings": {"chats": {str(chat_id): {"dontDisturbUntil": until}}}})

    async def mute_chat(self: "Client", chat_id: int, duration: Optional[float] = None) -> None:
        await self._set_dont_disturb(chat_id, -1 if duration is None else self.server_time + int(duration * 1000))

    async def unmute_chat(self: "Client", chat_id: int) -> None:
        await self._set_dont_disturb(chat_id, 0)

    async def resolve_link(self: "Client", link: str) -> ResolvedLink:
        payload = await self._request(Opcode.RESOLVE_LINK, {"link": link})
        resolved = ResolvedLink.parse(payload)
        if resolved.chat is not None:
            self.chats.setdefault(resolved.chat.id, resolved.chat)
        return resolved

    async def join_chat(self: "Client", link: str) -> Chat:
        return self._chat_from_response(await self._request(Opcode.JOIN_CHAT, {"link": link}))

    async def get_link_preview(self: "Client", url: str) -> Optional[LinkAttachment]:
        payload = await self._request(Opcode.GET_LINK_PREVIEW, {"text": url})
        for data in payload.get("attachments") or []:
            attachment = Attachment.parse(data)
            if isinstance(attachment, LinkAttachment):
                return attachment
        return None

    async def get_chat_media(
        self: "Client",
        chat_id: int,
        types: Iterable[ChatMediaType] = (ChatMediaType.PHOTO, ChatMediaType.VIDEO),
        limit: int = 50,
        before_id: Optional[int] = None,
        *,
        post_id: Optional[int] = None,
    ) -> ChatMedia:
        if before_id is None:
            messages = await self.get_history(chat_id, limit=1, post_id=post_id)
            if not messages:
                return ChatMedia()
            before_id = messages[-1].id
        request: Dict[str, Any] = {
            "chatId": Int64(chat_id),
            "messageId": Int64(before_id),
            "attachTypes": [ChatMediaType(media_type).value for media_type in types],
            "forward": 0,
            "backward": limit,
        }
        if post_id is not None:
            request["postId"] = Int64(post_id)
        payload = await self._request(Opcode.GET_CHAT_MEDIA, request)
        return ChatMedia(
            messages=[Message.parse(data, chat_id, post_id) for data in payload.get("messages") or []],
            total=int(payload.get("total") or 0),
        )

    async def get_common_chats(self: "Client", user_id: int, limit: int = 50) -> List[Chat]:
        payload = await self._request(Opcode.GET_COMMON_CHATS, {"userIds": [Int64(user_id)], "count": limit})
        return [Chat.parse(data) for data in payload.get("commonChats") or []]

    async def iter_common_chats(self: "Client", user_id: int, *, page_size: int = 50) -> AsyncIterator[Chat]:
        request = {"userIds": [Int64(user_id)], "count": page_size}
        async for data in self._iter_pages(Opcode.GET_COMMON_CHATS, request, "commonChats"):
            yield Chat.parse(data)

    async def get_similar_channels(self: "Client", chat_id: int) -> List[Chat]:
        channels = [Int64(chat.id) for chat in self.chats.values() if chat.type == ChatType.CHANNEL]
        payload = await self._request(Opcode.GET_SIMILAR_CHANNELS, {"chatId": Int64(chat_id), "userChatIds": channels})
        return [Chat.parse(data) for data in payload.get("chats") or []]

    async def save_draft(self: "Client", chat_id: int, text: str, reply_to: Optional[int] = None) -> int:
        draft: Dict[str, Any] = {"text": text, "elements": []}
        if reply_to:
            draft["replyTo"] = Int64(reply_to)
        payload = await self._request(Opcode.SAVE_DRAFT, {**self._draft_target(chat_id), "draft": draft})
        return int(payload.get("time") or 0)

    async def delete_draft(self: "Client", chat_id: int, time: Optional[int] = None) -> None:
        await self._request(
            Opcode.DISCARD_DRAFT,
            {**self._draft_target(chat_id), "time": time if time is not None else self.server_time},
        )

    def _draft_target(self: "Client", chat_id: int) -> Dict[str, Any]:
        chat = self.chats.get(chat_id)
        if self.me is not None and (chat_id == 0 or (chat is not None and chat.is_dialog)):
            return {"userId": Int64(chat_id ^ self.me.id)}
        return {"chatId": Int64(chat_id)}
