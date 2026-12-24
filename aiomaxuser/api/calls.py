from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional

from ..enums import Opcode
from ..transport import Int64
from ..types import Call

if TYPE_CHECKING:
    from ..client import Client


class CallsMixin:
    async def get_calls(self: "Client") -> List[Call]:
        payload = await self._request(Opcode.GET_CALLS, {"callHistorySync": 0})
        return [Call.parse(data) for data in payload.get("callHistoryItems") or []]

    async def delete_calls(self: "Client", call_ids: Optional[Iterable[int]] = None) -> None:
        request: Dict[str, Any] = {}
        if call_ids is not None:
            request["historyIds"] = [Int64(call_id) for call_id in call_ids]
        await self._request(Opcode.DELETE_CALLS, request)
