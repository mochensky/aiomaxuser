from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional

from ..enums import ChatType, Opcode, ReportTarget
from ..transport import Int64
from ..types import ReportReason

if TYPE_CHECKING:
    from ..client import Client

MESSAGE_TARGETS = {
    ChatType.DIALOG: ReportTarget.DIALOG_MESSAGE,
    ChatType.CHAT: ReportTarget.GROUP_MESSAGE,
    ChatType.CHANNEL: ReportTarget.CHANNEL_MESSAGE,
}


class ReportsMixin:
    async def get_report_reasons(self: "Client", target: ReportTarget) -> List[ReportReason]:
        payload = await self._request(Opcode.GET_REPORT_REASONS, {"complainSync": 0})
        for item in payload.get("complains") or []:
            if item.get("typeId") == target:
                return [
                    ReportReason(id=int(reason.get("reasonId") or 0), title=str(reason.get("reasonTitle") or ""))
                    for reason in item.get("reasons") or []
                ]
        return []

    async def _report(
        self: "Client",
        target: ReportTarget,
        ids: Iterable[int],
        reason_id: int,
        parent_id: Optional[int] = None,
        post_id: Optional[int] = None,
    ) -> None:
        request: Dict[str, Any] = {
            "typeId": int(target),
            "ids": [Int64(item_id) for item_id in ids],
            "reasonId": reason_id,
        }
        if parent_id is not None:
            request["parentId"] = Int64(parent_id)
        if post_id is not None:
            request["postId"] = Int64(post_id)
        await self._request(Opcode.REPORT, request)

    async def report_messages(
        self: "Client",
        chat_id: int,
        message_ids: Iterable[int],
        reason_id: int,
        *,
        post_id: Optional[int] = None,
    ) -> None:
        chat = await self.get_chat(chat_id)
        target = MESSAGE_TARGETS.get(chat.type if chat else ChatType.CHAT, ReportTarget.GROUP_MESSAGE)
        await self._report(target, message_ids, reason_id, chat_id, post_id)

    async def report_chat(self: "Client", chat_id: int, reason_id: int) -> None:
        chat = await self.get_chat(chat_id)
        is_channel = chat is not None and chat.type == ChatType.CHANNEL
        await self._report(ReportTarget.CHANNEL if is_channel else ReportTarget.GROUP, [chat_id], reason_id)

    async def report_user(self: "Client", user_id: int, reason_id: int) -> None:
        user = self.users.get(user_id) or await self.get_user(user_id)
        await self._report(ReportTarget.BOT if user and user.is_bot else ReportTarget.USER, [user_id], reason_id)
