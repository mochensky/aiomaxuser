from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncIterator, Iterable, List, Optional, Sequence

from ..enums import AttachmentType, Opcode, PollSettings
from ..transport import Int64
from ..types import Message, PollAnswer, PollAttachment, PollVoter

if TYPE_CHECKING:
    from ..client import Client


class PollsMixin:
    async def send_poll(
        self: "Client",
        chat_id: int,
        title: str,
        answers: Sequence[str],
        settings: PollSettings = PollSettings.NONE,
        **options: Any,
    ) -> Message:
        poll = PollAttachment(
            type=AttachmentType.POLL,
            title=title,
            answers=[PollAnswer(id=index, text=text) for index, text in enumerate(answers)],
            settings=settings,
        )
        return await self.send_message(chat_id, attachments=[poll], **options)

    async def vote(
        self: "Client",
        chat_id: int,
        message_id: int,
        poll: PollAttachment,
        answer_ids: Iterable[int],
    ) -> PollAttachment:
        payload = await self._request(
            Opcode.VOTE,
            {
                "chatId": Int64(chat_id),
                "messageId": Int64(message_id),
                "pollId": Int64(poll.poll_id),
                "answersIds": list(answer_ids),
            },
        )
        return PollAttachment.from_dict({**poll.raw, "state": payload.get("state")})

    async def retract_vote(self: "Client", chat_id: int, message_id: int, poll: PollAttachment) -> PollAttachment:
        return await self.vote(chat_id, message_id, poll, ())

    async def get_poll(self: "Client", chat_id: int, message_id: int, poll_id: int) -> Optional[PollAttachment]:
        payload = await self._request(
            Opcode.GET_POLLS,
            {"chatId": Int64(chat_id), "polls": [{"messageId": Int64(message_id), "pollId": Int64(poll_id)}]},
        )
        polls = [data for data in payload.get("polls") or [] if isinstance(data, dict)]
        return PollAttachment.from_dict(polls[0]) if polls else None

    async def get_poll_voters(
        self: "Client",
        chat_id: int,
        message_id: int,
        poll_id: int,
        answer_id: int,
        limit: int = 30,
    ) -> List[PollVoter]:
        payload = await self._request(
            Opcode.GET_POLL_VOTERS,
            {
                "chatId": Int64(chat_id),
                "messageId": Int64(message_id),
                "pollId": Int64(poll_id),
                "answerId": answer_id,
                "count": limit,
            },
        )
        return [PollVoter.parse(data) for data in payload.get("voters") or []]

    async def iter_poll_voters(
        self: "Client",
        chat_id: int,
        message_id: int,
        poll_id: int,
        answer_id: int,
        *,
        page_size: int = 30,
    ) -> AsyncIterator[PollVoter]:
        request = {
            "chatId": Int64(chat_id),
            "messageId": Int64(message_id),
            "pollId": Int64(poll_id),
            "answerId": answer_id,
            "count": page_size,
        }
        async for data in self._iter_pages(Opcode.GET_POLL_VOTERS, request, "voters"):
            yield PollVoter.parse(data)

    async def close_poll(self: "Client", chat_id: int, message_id: int, poll: PollAttachment) -> Message:
        request = {**poll.to_request(), "settings": int(poll.settings | PollSettings.CLOSED)}
        payload = await self._request(
            Opcode.EDIT_MESSAGE,
            {"chatId": Int64(chat_id), "messageId": Int64(message_id), "attachments": [request]},
        )
        return self._message_from_response(payload, chat_id)
