from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional

from ..enums import Opcode
from ..transport import Int64
from ..types import BotCommand, BotInfo, BotLink, Button, KeyboardAttachment, Message

if TYPE_CHECKING:
    from ..client import Client


class BotsMixin:
    async def start_bot(self: "Client", bot_id: int, payload: Optional[str] = None) -> Message:
        chat_id = self.dialog_id(bot_id)
        control: Dict[str, Any] = {"event": "botStarted"}
        if payload is not None:
            control["startPayload"] = payload
        return self._message_from_response(await self._send_control(chat_id, control), chat_id)

    async def stop_bot(self: "Client", bot_id: int) -> None:
        await self._request(Opcode.SUSPEND_BOT, {"botId": Int64(bot_id), "value": True})

    async def press_button(
        self: "Client",
        chat_id: int,
        keyboard: KeyboardAttachment,
        button: Button,
    ) -> Optional[Message]:
        request: Dict[str, Any] = {"callbackId": keyboard.callback_id, "type": button.type}
        if button.payload:
            request["payload"] = button.payload
        request["timestamp"] = self.server_time
        payload = await self._request(Opcode.PRESS_BUTTON, request)
        return Message.parse(payload["message"], chat_id) if isinstance(payload.get("message"), dict) else None

    async def get_bot_info(self: "Client", bot_id: int) -> BotInfo:
        return BotInfo.parse(await self._request(Opcode.GET_BOT_INFO, {"botId": Int64(bot_id)}))

    async def resolve_bot_link(self: "Client", url: str) -> Optional[BotLink]:
        payload = await self._request(Opcode.RESOLVE_BOT_LINK, {"url": url})
        if not payload.get("botId"):
            return None
        return BotLink(bot_id=int(payload["botId"]), start_param=payload.get("startParam") or None)

    async def get_bot_commands(self: "Client", bot_id: int) -> List[BotCommand]:
        return (await self.get_bot_info(bot_id)).commands

    async def get_chat_bot_commands(self: "Client", chat_id: int) -> List[BotCommand]:
        payload = await self._request(Opcode.GET_BOT_COMMANDS, {"chatId": Int64(chat_id)})
        return [BotCommand.parse(data) for data in payload.get("commands") or []]

    async def get_web_app_url(
        self: "Client",
        bot_id: int,
        chat_id: Optional[int] = None,
        start_param: Optional[str] = None,
    ) -> str:
        request: Dict[str, Any] = {
            "botId": Int64(bot_id),
            "chatId": Int64(chat_id if chat_id is not None else self.dialog_id(bot_id)),
        }
        if start_param:
            request["startParam"] = start_param
        payload = await self._request(Opcode.GET_WEB_APP, request)
        return str(payload.get("url") or "")
