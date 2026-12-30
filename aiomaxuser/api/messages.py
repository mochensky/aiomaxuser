from __future__ import annotations

import time
from datetime import datetime
from typing import TYPE_CHECKING, Any, AsyncIterator, Dict, Iterable, List, Optional, Sequence, Set, Union

from ..enums import AttachmentType, MemberType, Opcode
from ..errors import InvalidResponseError
from ..formatting import prepare_text
from ..transport import Int64
from ..types import (
    Attachment,
    Chat,
    ContactAttachment,
    Element,
    LocationAttachment,
    Message,
    MessageViews,
    StickerAttachment,
)

if TYPE_CHECKING:
    from ..client import Client

SendTime = Union[int, datetime]

DELETE_LIMIT = 100
TYPED_ID_CHANNEL = 2
TYPED_ID_POST = 3


def _attachments_request(attachments: Iterable[Attachment]) -> List[Dict[str, Any]]:
    requests = []
    for attachment in attachments:
        request = attachment.to_request()
        if request is None:
            raise ValueError(f"attachment of type {attachment.type.value} cannot be sent")
        requests.append(request)
    return requests


def _scheduled(send_at: SendTime) -> Dict[str, int]:
    return {"timeToFire": int(send_at.timestamp() * 1000) if isinstance(send_at, datetime) else int(send_at)}


def _comment_author(author_id: int) -> Dict[str, Any]:
    if author_id < 0:
        return {"chatId": {"type": TYPED_ID_CHANNEL, "primaryId": Int64(author_id)}}
    return {"userId": Int64(author_id)}


class MessagesMixin:
    async def get_history(
        self: "Client",
        chat_id: int,
        limit: int = 30,
        before: Optional[int] = None,
        after: int = 0,
        *,
        post_id: Optional[int] = None,
    ) -> List[Message]:
        request: Dict[str, Any] = {
            "chatId": Int64(chat_id),
            "from": before if before is not None else self.server_time,
            "forward": after,
            "backward": limit,
            "getMessages": True,
        }
        if post_id is not None:
            request["postId"] = Int64(post_id)
        payload = await self._request(Opcode.GET_MESSAGES, request)
        messages = [Message.parse(data, chat_id, post_id) for data in payload.get("messages") or []]
        return sorted(messages, key=lambda message: (message.time, message.id))

    async def iter_history(
        self: "Client",
        chat_id: int,
        before: Optional[int] = None,
        *,
        post_id: Optional[int] = None,
        page_size: int = 100,
    ) -> AsyncIterator[Message]:
        previous_ids: Set[int] = set()
        while True:
            page = await self.get_history(chat_id, page_size, before, post_id=post_id)
            messages = [message for message in page if message.id not in previous_ids]
            if not messages:
                return
            for message in reversed(messages):
                yield message
            before = messages[0].time
            previous_ids = {message.id for message in page}

    async def get_scheduled_messages(self: "Client", chat_id: int, limit: int = 100) -> List[Message]:
        payload = await self._request(
            Opcode.GET_MESSAGES,
            {"chatId": Int64(chat_id), "from": 1, "forward": limit, "getMessages": True, "itemType": "DELAYED"},
        )
        messages = [Message.parse(data, chat_id) for data in payload.get("messages") or []]
        return sorted(messages, key=lambda message: (message.scheduled_time or 0, message.id))

    async def get_messages(
        self: "Client",
        chat_id: int,
        message_ids: Iterable[int],
        *,
        post_id: Optional[int] = None,
    ) -> List[Message]:
        request: Dict[str, Any] = {
            "chatId": Int64(chat_id),
            "messageIds": [Int64(message_id) for message_id in message_ids],
        }
        if post_id is not None:
            request["postId"] = Int64(post_id)
        payload = await self._request(Opcode.GET_MESSAGES_BY_ID, request)
        return [Message.parse(data, chat_id, post_id) for data in payload.get("messages") or []]

    async def get_message(
        self: "Client",
        chat_id: int,
        message_id: int,
        *,
        post_id: Optional[int] = None,
    ) -> Optional[Message]:
        messages = await self.get_messages(chat_id, [message_id], post_id=post_id)
        return messages[0] if messages else None

    async def get_message_views(self: "Client", chat_id: int, message_ids: Iterable[int]) -> Dict[int, MessageViews]:
        payload = await self._request(
            Opcode.GET_MESSAGE_STATS,
            {"chatId": Int64(chat_id), "messageIds": [Int64(message_id) for message_id in message_ids], "readOnly": True},
        )
        stats = payload.get("stats")
        if not isinstance(stats, dict):
            return {}
        return {int(message_id): MessageViews.parse(data) for message_id, data in stats.items()}

    async def get_comment_counts(self: "Client", chat_id: int, post_ids: Iterable[int]) -> Dict[int, int]:
        payload = await self._request(
            Opcode.GET_COMMENTS_INFO,
            {"chatId": Int64(chat_id), "postIds": [Int64(post_id) for post_id in post_ids]},
        )
        return {
            int(data["postId"]): int((data.get("commentsInfo") or {}).get("totalCount") or 0)
            for data in payload.get("commentsInfoUpdates") or []
        }

    def _next_cid(self: "Client") -> int:
        cid = -int(time.time() * 1000)
        if cid >= self._last_cid:
            cid = self._last_cid - 1
        self._last_cid = cid
        return cid

    def _message_from_response(
        self: "Client",
        payload: Dict[str, Any],
        chat_id: int,
        post_id: Optional[int] = None,
    ) -> Message:
        data = payload.get("message")
        if not isinstance(data, dict):
            raise InvalidResponseError("no message in response")
        return Message.parse(data, chat_id, post_id)

    async def _send_message(
        self: "Client",
        chat_id: int,
        message: Dict[str, Any],
        *,
        notify: bool,
        silent: bool,
        send_at: Optional[SendTime],
        post_id: Optional[int] = None,
        channel_id: Optional[int] = None,
    ) -> Message:
        request: Dict[str, Any] = {"chatId": Int64(chat_id)}
        if post_id is not None:
            request["postId"] = Int64(post_id)
        if send_at is not None:
            message["delayedAttributes"] = _scheduled(send_at)
        if channel_id is not None:
            message["type"] = "CHANNEL"
            request["type"] = "CHANNEL"
            if channel_id != chat_id:
                request["senderId"] = Int64(channel_id)
        request["message"] = message
        request["notify"] = notify
        if silent:
            request["silent"] = True
        payload = await self._request(Opcode.SEND_MESSAGE, request)
        parsed = self._message_from_response(payload, chat_id, post_id)
        if post_id is None and send_at is None:
            self._apply_message(parsed, payload)
        return parsed

    async def send_message(
        self: "Client",
        chat_id: int,
        text: str = "",
        *,
        parse_mode: Optional[str] = None,
        elements: Optional[Sequence[Element]] = None,
        reply_to: Optional[int] = None,
        attachments: Sequence[Attachment] = (),
        notify: bool = True,
        silent: bool = False,
        send_at: Optional[SendTime] = None,
        post_id: Optional[int] = None,
        channel_id: Optional[int] = None,
    ) -> Message:
        text, elements = prepare_text(text, parse_mode, elements)
        message: Dict[str, Any] = {}
        if text:
            message["text"] = text
        message["cid"] = Int64(self._next_cid())
        if text:
            message["elements"] = [element.to_request() for element in elements]
        if reply_to:
            message["link"] = {"type": "REPLY", "messageId": Int64(reply_to)}
        message["attaches"] = _attachments_request(attachments)
        return await self._send_message(
            chat_id,
            message,
            notify=notify,
            silent=silent,
            send_at=send_at,
            post_id=post_id,
            channel_id=channel_id,
        )

    async def send_sticker(self: "Client", chat_id: int, sticker_id: int, **options: Any) -> Message:
        sticker = StickerAttachment(type=AttachmentType.STICKER, sticker_id=sticker_id)
        return await self.send_message(chat_id, attachments=[sticker], **options)

    async def send_contact(self: "Client", chat_id: int, user_id: int, **options: Any) -> Message:
        contact = ContactAttachment(type=AttachmentType.CONTACT, contact_id=user_id)
        return await self.send_message(chat_id, attachments=[contact], **options)

    async def send_location(
        self: "Client",
        chat_id: int,
        latitude: float,
        longitude: float,
        **options: Any,
    ) -> Message:
        location = LocationAttachment(type=AttachmentType.LOCATION, latitude=latitude, longitude=longitude)
        return await self.send_message(chat_id, attachments=[location], **options)

    async def forward_message(
        self: "Client",
        chat_id: int,
        from_chat_id: int,
        message_id: int,
        *,
        from_post_id: Optional[int] = None,
        notify: bool = True,
        silent: bool = False,
        send_at: Optional[SendTime] = None,
    ) -> Message:
        link = {"type": "FORWARD", "messageId": Int64(message_id), "chatId": Int64(from_chat_id)}
        if from_post_id is not None:
            link["postId"] = Int64(from_post_id)
        message: Dict[str, Any] = {
            "cid": Int64(self._next_cid()),
            "link": link,
            "attaches": [],
        }
        return await self._send_message(
            chat_id,
            message,
            notify=notify,
            silent=silent,
            send_at=send_at,
        )

    async def edit_message(
        self: "Client",
        chat_id: int,
        message_id: int,
        text: str,
        *,
        parse_mode: Optional[str] = None,
        elements: Optional[Sequence[Element]] = None,
        attachments: Optional[Sequence[Attachment]] = None,
        send_at: Optional[SendTime] = None,
        post_id: Optional[int] = None,
    ) -> Message:
        text, elements = prepare_text(text, parse_mode, elements)
        request: Dict[str, Any] = {"chatId": Int64(chat_id)}
        if post_id is not None:
            request["postId"] = Int64(post_id)
        request |= {
            "messageId": Int64(message_id),
            "text": text,
            "elements": [element.to_request() for element in elements],
        }
        if attachments is not None:
            request["attachments"] = _attachments_request(attachments)
        if send_at is not None:
            request["delayedAttributes"] = _scheduled(send_at)
        payload = await self._request(Opcode.EDIT_MESSAGE, request)
        return self._message_from_response(payload, chat_id, post_id)

    async def delete_messages(
        self: "Client",
        chat_id: int,
        message_ids: Iterable[int],
        *,
        for_everyone: bool = True,
        post_id: Optional[int] = None,
    ) -> None:
        fields: Dict[str, Any] = {"forMe": not for_everyone}
        if post_id is not None:
            fields["postId"] = Int64(post_id)
        await self._delete_messages(chat_id, message_ids, fields)

    async def delete_comment(self: "Client", chat_id: int, post_id: int, message_id: int, author_id: int) -> None:
        request: Dict[str, Any] = {
            "chatId": Int64(chat_id),
            "messageId": Int64(message_id),
            "ci": {"type": TYPED_ID_POST, "primaryId": Int64(chat_id), "secondaryId": Int64(post_id)},
            "authorId": _comment_author(author_id),
            "postId": Int64(post_id),
        }
        if author_id > 0:
            request["userId"] = Int64(author_id)
        await self._request(Opcode.DELETE_COMMENT, request)

    async def _update_commenter(
        self: "Client",
        chat_id: int,
        author_id: int,
        operation: str,
        **fields: Any,
    ) -> Chat:
        request: Dict[str, Any] = {"chatId": Int64(chat_id), "members": [_comment_author(author_id)]}
        if author_id > 0:
            request["userIds"] = [Int64(author_id)]
        request |= {"operation": operation, "type": MemberType.COMMENTS_BLOCKED.value, **fields}
        return await self._updated_chat(await self._request(Opcode.UPDATE_MEMBERS, request), chat_id)

    async def block_commenter(
        self: "Client",
        chat_id: int,
        post_id: int,
        message_id: int,
        author_id: int,
        *,
        delete_messages: bool = False,
    ) -> Chat:
        return await self._update_commenter(
            chat_id,
            author_id,
            "add",
            postId=Int64(post_id),
            messageId=Int64(message_id),
            cleanMsgPeriod=-1 if delete_messages else 0,
        )

    async def unblock_commenter(self: "Client", chat_id: int, author_id: int) -> Chat:
        return await self._update_commenter(chat_id, author_id, "remove")

    async def delete_scheduled_messages(self: "Client", chat_id: int, message_ids: Iterable[int]) -> None:
        await self._delete_messages(chat_id, message_ids, {"forMe": False, "itemType": "DELAYED"})

    async def _delete_messages(
        self: "Client",
        chat_id: int,
        message_ids: Iterable[int],
        fields: Dict[str, Any],
    ) -> None:
        ids = [Int64(message_id) for message_id in message_ids]
        for start in range(0, len(ids), DELETE_LIMIT):
            await self._request(
                Opcode.DELETE_MESSAGE,
                {"chatId": Int64(chat_id), "messageIds": ids[start:start + DELETE_LIMIT], **fields},
            )
