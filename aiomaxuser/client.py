from __future__ import annotations

import asyncio
import inspect
import logging
import time
from collections import defaultdict
from typing import Any, AsyncIterator, Callable, Dict, List, Optional, TypeVar

from .api import (
    BotsMixin,
    CallsMixin,
    ChatsMixin,
    ContactsMixin,
    FoldersMixin,
    GroupsMixin,
    MediaMixin,
    MessagesMixin,
    PollsMixin,
    ReactionsMixin,
    ReportsMixin,
    SearchMixin,
    SessionsMixin,
    StickersMixin,
    StoriesMixin,
)
from .config import Config
from .enums import Opcode
from .errors import ConnectionClosedError, SessionExpiredError
from .events import EventsMixin
from .transport import Connection, Frame, Int64
from .types import Chat, Profile, User
from .versions import update_app_version

logger = logging.getLogger("aiomaxuser")

Handler = TypeVar("Handler", bound=Callable[..., Any])


class Client(
    EventsMixin,
    ChatsMixin,
    GroupsMixin,
    ContactsMixin,
    SessionsMixin,
    MessagesMixin,
    ReactionsMixin,
    PollsMixin,
    StickersMixin,
    FoldersMixin,
    StoriesMixin,
    BotsMixin,
    CallsMixin,
    ReportsMixin,
    SearchMixin,
    MediaMixin,
):
    def __init__(self, config: Config) -> None:
        self.config = config
        self.me: Optional[Profile] = None
        self.chats: Dict[int, Chat] = {}
        self.users: Dict[int, User] = {}
        self.settings: Dict[str, Any] = {}
        self._connection = Connection(config, self._handle_frame, self._handle_close)
        self._handlers: Dict[str, List[Callable[..., Any]]] = defaultdict(list)
        self._time_offset = 0
        self._last_cid = 0
        self._chats_marker = 0
        self._all_chats_loaded = False
        self._attach_waiters: Dict[str, "asyncio.Future[Optional[str]]"] = {}
        self._version_checked = False
        self._running = False
        self._stopped = asyncio.Event()
        self._reconnect_task: Optional[asyncio.Task[None]] = None

    async def __aenter__(self) -> "Client":
        await self.start()
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.stop()

    @property
    def connected(self) -> bool:
        return self._connection.connected

    @property
    def contacts(self) -> List[User]:
        return [user for user in self.users.values() if user.is_contact]

    def dialog_id(self, user_id: int) -> int:
        if self.me is None:
            raise ConnectionClosedError("not connected")
        return self.me.id ^ user_id

    @property
    def server_time(self) -> int:
        return int(time.time() * 1000) + self._time_offset

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._stopped.clear()
        try:
            await self._connect()
        except BaseException:
            self._running = False
            self._stopped.set()
            await self._connection.close()
            raise

    async def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        if self._reconnect_task is not None:
            self._reconnect_task.cancel()
            self._reconnect_task = None
        await self._connection.close()
        self._stopped.set()

    async def idle(self) -> None:
        await self._stopped.wait()

    async def set_ghost_mode(self, enabled: bool) -> None:
        self.config.ghost_mode = enabled
        if self.connected:
            await self._connection.ping()

    async def show_online(self, duration: float = 60.0) -> None:
        if self._connection.show_online(duration) and self.connected:
            await self._connection.ping()

    def on(self, event: str) -> Callable[[Handler], Handler]:
        def decorator(handler: Handler) -> Handler:
            self._handlers[event].append(handler)
            return handler

        return decorator

    def on_message(self, handler: Handler) -> Handler:
        return self.on("message")(handler)

    def on_message_edit(self, handler: Handler) -> Handler:
        return self.on("message_edit")(handler)

    def on_message_delete(self, handler: Handler) -> Handler:
        return self.on("message_delete")(handler)

    def on_messages_delete(self, handler: Handler) -> Handler:
        return self.on("messages_delete")(handler)

    def on_reactions(self, handler: Handler) -> Handler:
        return self.on("reactions")(handler)

    def on_read(self, handler: Handler) -> Handler:
        return self.on("read")(handler)

    def on_typing(self, handler: Handler) -> Handler:
        return self.on("typing")(handler)

    def on_pinned(self, handler: Handler) -> Handler:
        return self.on("pinned")(handler)

    def on_scheduled(self, handler: Handler) -> Handler:
        return self.on("scheduled")(handler)

    def on_draft(self, handler: Handler) -> Handler:
        return self.on("draft")(handler)

    def on_transcription(self, handler: Handler) -> Handler:
        return self.on("transcription")(handler)

    def on_chat(self, handler: Handler) -> Handler:
        return self.on("chat")(handler)

    def on_contact(self, handler: Handler) -> Handler:
        return self.on("contact")(handler)

    def on_profile(self, handler: Handler) -> Handler:
        return self.on("profile")(handler)

    def on_settings(self, handler: Handler) -> Handler:
        return self.on("settings")(handler)

    def on_folders(self, handler: Handler) -> Handler:
        return self.on("folders")(handler)

    def on_stories(self, handler: Handler) -> Handler:
        return self.on("stories")(handler)

    def on_call(self, handler: Handler) -> Handler:
        return self.on("call")(handler)

    def on_call_history(self, handler: Handler) -> Handler:
        return self.on("call_history")(handler)

    def on_presence(self, handler: Handler) -> Handler:
        return self.on("presence")(handler)

    def on_connect(self, handler: Handler) -> Handler:
        return self.on("connect")(handler)

    def on_disconnect(self, handler: Handler) -> Handler:
        return self.on("disconnect")(handler)

    def on_token(self, handler: Handler) -> Handler:
        return self.on("token")(handler)

    def on_session_expired(self, handler: Handler) -> Handler:
        return self.on("session_expired")(handler)

    def on_raw(self, handler: Handler) -> Handler:
        return self.on("raw")(handler)

    async def _emit(self, event: str, *args: Any) -> None:
        for handler in list(self._handlers.get(event, ())):
            try:
                result = handler(*args)
                if inspect.isawaitable(result):
                    await result
            except Exception:
                logger.exception("Handler of the %s event failed", event)

    async def _request(self, opcode: Opcode, payload: Any = None, timeout: Optional[float] = None) -> Dict[str, Any]:
        result = await self._connection.request(opcode, payload, timeout)
        return result if isinstance(result, dict) else {}

    async def _iter_pages(
        self,
        opcode: Opcode,
        request: Dict[str, Any],
        key: str,
        *,
        int64_marker: bool = False,
    ) -> AsyncIterator[Any]:
        marker = None
        while True:
            payload = await self._request(opcode, request)
            items = payload.get(key) or []
            for item in items:
                yield item
            next_marker = payload.get("marker")
            if not items or not next_marker or next_marker == marker:
                return
            marker = next_marker
            request = {**request, "marker": Int64(marker) if int64_marker else marker}

    async def _send(self, opcode: Opcode, payload: Any = None) -> None:
        await self._connection.send(opcode, payload)

    async def _set_token(self, token: Any) -> None:
        if isinstance(token, str) and token and token != self.config.token:
            self.config.token = token
            await self._emit("token", token)

    async def _connect(self) -> None:
        if self.config.auto_update_version and not self._version_checked:
            await update_app_version(self.config.user_agent, self.config.proxy)
            self._version_checked = True
        await self._connection.connect()
        await self._connection.init()
        started = time.time()
        payload = await self._request(
            Opcode.AUTH,
            {
                "token": self.config.token,
                "chatsCount": self.config.chats_count,
                "interactive": self._connection.interactive,
                "chatsSync": 0,
                "contactsSync": 0,
                "presenceSync": -1,
                "draftsSync": -1,
            },
        )
        server_time = payload.get("time")
        if isinstance(server_time, int):
            self._time_offset = server_time - int((started + time.time()) * 500)
        self.me = Profile.parse(payload.get("profile"))
        self.chats = {}
        for chat_data in payload.get("chats") or []:
            self._store_chat(chat_data)
        for user_data in payload.get("contacts") or []:
            user = User.parse(user_data)
            self.users[user.id] = user
        self._chats_marker = int(payload.get("chatMarker") or 0)
        self._update_settings(payload.get("config"))
        await self._set_token(payload.get("token"))
        if self._all_chats_loaded:
            await self.load_all_chats()
        logger.info("Logged in as %s (ID: %d)", self.me.full_name, self.me.id)
        await self._emit("connect")

    async def _handle_close(self, reason: str) -> None:
        await self._emit("disconnect", reason)
        if not self._running:
            return
        if not self.config.auto_reconnect:
            await self.stop()
            return
        if self._reconnect_task is None or self._reconnect_task.done():
            self._reconnect_task = asyncio.create_task(self._reconnect())

    async def _reconnect(self) -> None:
        delay = self.config.reconnect_delay
        while self._running:
            await asyncio.sleep(delay)
            try:
                await self._connection.close()
                await self._connect()
                logger.info("Reconnected")
                return
            except SessionExpiredError as error:
                logger.error("MAX session is no longer valid: %s", error)
                await self._emit("session_expired", error)
                await self.stop()
                return
            except Exception as error:
                logger.warning("Reconnect failed: %s, retrying in %.0f s", error, delay)
                delay = min(delay * 2, self.config.max_reconnect_delay)

    async def _handle_frame(self, frame: Frame) -> None:
        await self._emit("raw", frame)
        payload = frame.payload if isinstance(frame.payload, dict) else {}
        await self._handle_event(frame.opcode, payload)

    def _store_chat(self, data: Any) -> Optional[Chat]:
        if not isinstance(data, dict):
            return None
        chat = Chat.parse(data)
        if chat.status == "REMOVED":
            self.chats.pop(chat.id, None)
        else:
            self.chats[chat.id] = chat
        return chat

    def _update_settings(self, config: Any) -> None:
        settings = config.get("user") if isinstance(config, dict) else None
        if isinstance(settings, dict):
            self.settings.update(settings)
