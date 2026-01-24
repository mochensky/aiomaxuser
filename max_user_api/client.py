import asyncio
from datetime import datetime
from functools import wraps
from typing import List, Optional, Callable

import websockets

from .config import Config
from .connection import Connection
from .enums import Opcode, MessageStatus
from .exceptions import ConnectionError, InvalidResponseError
from .models import Me, Chat, Message, Contact, FileAttachment, Folder, VideoAttachment
from .parsers import parse_profile, parse_chats, parse_message
from .parsers.contact import parse_contacts
from .parsers.folder import parse_folders


class Client:
    def __init__(self, config: Config):
        self.current_subscribed_chat_id = None
        self.config = config
        self.connection = Connection(config, self)
        self.me: Optional[Me] = None
        self.chats: List[Chat] = []
        self.connection_time: Optional[datetime] = None
        self.disconnection_time: Optional[datetime] = None
        self._message_handlers: List[Callable[[Message], None]] = []
        self._deleted_handlers: List[Callable[[Message], None]] = []
        self._edited_handlers: List[Callable[[Message], None]] = []
        self._before_reconnect_handlers: List[Callable[[str], None]] = []
        self._after_reconnect_handlers: List[Callable[[], None]] = []
        self._disconnected_handlers: List[Callable[[str], None]] = []
        self._start_handlers: List[Callable[[], None]] = []
        self._stop_handlers: List[Callable[[], None]] = []
        self._connected_handlers: List[Callable[[], None]] = []
        self._from_websocket_handlers: List[Callable[[str], None]] = []
        self._to_websocket_handlers: List[Callable[[str], None]] = []

        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._stopping = False

    def on_message(self, func: Callable[[Message], None]) -> Callable[[Message], None]:
        @wraps(func)
        async def wrapper(message: Message):
            await func(message)

        self._message_handlers.append(wrapper)
        return wrapper

    def on_deleted(self, func: Callable[[Message], None]) -> Callable[[Message], None]:
        @wraps(func)
        async def wrapper(message: Message):
            await func(message)

        self._deleted_handlers.append(wrapper)
        return wrapper

    def on_edited(self, func: Callable[[Message], None]) -> Callable[[Message], None]:
        @wraps(func)
        async def wrapper(message: Message):
            await func(message)

        self._edited_handlers.append(wrapper)
        return wrapper

    def on_before_reconnect(self, func: Callable[[str], None]) -> Callable[[str], None]:
        @wraps(func)
        async def wrapper(reason: str):
            await func(reason)

        self._before_reconnect_handlers.append(wrapper)
        return wrapper

    def on_after_reconnect(self, func: Callable[[], None]) -> Callable[[], None]:
        @wraps(func)
        async def wrapper():
            await func()

        self._after_reconnect_handlers.append(wrapper)
        return wrapper

    def on_disconnected(self, func: Callable[[str], None]) -> Callable[[str], None]:
        @wraps(func)
        async def wrapper(reason: str):
            await func(reason)

        self._disconnected_handlers.append(wrapper)
        return wrapper

    def on_start(self, func: Callable[[], None]) -> Callable[[], None]:
        @wraps(func)
        async def wrapper():
            await func()

        self._start_handlers.append(wrapper)
        return wrapper

    def on_stop(self, func: Callable[[], None]) -> Callable[[], None]:
        @wraps(func)
        async def wrapper():
            await func()

        self._stop_handlers.append(wrapper)
        return wrapper

    def on_connected(self, func: Callable[[], None]) -> Callable[[], None]:
        @wraps(func)
        async def wrapper():
            await func()

        self._connected_handlers.append(wrapper)
        return wrapper

    def on_from_websocket(self, func: Callable[[str], None]) -> Callable[[str], None]:
        @wraps(func)
        async def wrapper(data: str):
            await func(data)

        self._from_websocket_handlers.append(wrapper)
        return wrapper

    def on_to_websocket(self, func: Callable[[str], None]) -> Callable[[str], None]:
        @wraps(func)
        async def wrapper(data: str):
            await func(data)

        self._to_websocket_handlers.append(wrapper)
        return wrapper

    async def connect(self):
        await self.connection.connect()
        response = await self.connection.authenticate()
        self.me = parse_profile(response["payload"])
        self.chats = parse_chats(response["payload"].get("chats", []))
        self.connection_time = datetime.now()

        for handler in self._connected_handlers:
            await handler()

    async def start(self):
        if self._running:
            return

        await self.connect()
        self._running = True

        for handler in self._start_handlers:
            await handler()

        self._task = asyncio.create_task(self._run_event_loop())

    async def _run_event_loop(self):
        while self._running and not self._stopping:
            try:
                if not self.connection.connected:
                    reason = "Connection lost"
                    for handler in self._disconnected_handlers:
                        await handler(reason)
                    if self.config.auto_reconnect and not self._stopping:
                        for handler in self._before_reconnect_handlers:
                            await handler(reason)
                        await self.connection._handle_reconnect(reason)
                    else:
                        break

                response = await self.connection.receive()
                if response.get("opcode") == Opcode.ON_MESSAGE:
                    await self._handle_message(response)
            except websockets.ConnectionClosed as e:
                reason = f"WebSocket closed: {str(e)}"
                for handler in self._disconnected_handlers:
                    await handler(reason)
                if self.config.auto_reconnect and not self._stopping:
                    for handler in self._before_reconnect_handlers:
                        await handler(reason)
                    await self.connection._handle_reconnect(reason)
                else:
                    self._running = False
                    break
            except Exception as e:
                reason = f"Event loop error: {str(e)}"
                for handler in self._disconnected_handlers:
                    await handler(reason)
                if self.config.auto_reconnect and not self._stopping:
                    for handler in self._before_reconnect_handlers:
                        await handler(reason)
                    await self.connection._handle_reconnect(reason)
                else:
                    self._running = False
                    break
            await asyncio.sleep(0.01)

    async def stop(self):
        if not self._running:
            return
        self._stopping = True
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        for handler in self._stop_handlers:
            await handler()

        await self.close()

    async def _handle_message(self, message_data: dict):
        message = parse_message(
            message_data["payload"]["message"], message_data["payload"]["chatId"]
        )
        if message.status == MessageStatus.NORMAL:
            for handler in self._message_handlers:
                await handler(message)
        elif message.status == MessageStatus.EDITED:
            for handler in self._edited_handlers:
                await handler(message)
        elif message.status == MessageStatus.REMOVED:
            for handler in self._deleted_handlers:
                await handler(message)

    async def get_contacts(self, contact_ids: List[int]) -> List[Contact]:
        if not self.connection.connected:
            raise ConnectionError("WebSocket not connected")
        req_data = self.connection.request_builder.get_contacts(contact_ids)
        response = await self.connection.send_and_receive(req_data)
        if response.get("opcode") != Opcode.GET_CONTACTS or response.get("cmd") != 1:
            raise InvalidResponseError("Invalid contacts response")
        return parse_contacts(response["payload"]["contacts"])

    async def get_chats(self) -> List[Chat]:
        if not self.connection.connected:
            raise ConnectionError("WebSocket not connected")
        if not self.chats:
            raise InvalidResponseError("No chat data available")
        return self.chats

    async def get_chat(self, chat_id: int) -> Optional[Chat]:
        if not self.connection.connected:
            raise ConnectionError("WebSocket not connected")
        for chat in self.chats:
            if chat.id == chat_id:
                return chat
        return None

    async def get_folders(self) -> List[Folder]:
        if not self.connection.connected:
            raise ConnectionError("WebSocket not connected")
        req_data = self.connection.request_builder.get_folders()
        response = await self.connection.send_and_receive(req_data)
        if response.get("opcode") != Opcode.GET_FOLDERS or response.get("cmd") != 1:
            raise InvalidResponseError("Invalid folders response")
        return parse_folders(response["payload"]["folders"])

    async def get_messages(
            self,
            chat_id: int,
            backward: int = 30,
            forward: int = 0,
            from_time: Optional[int] = None,
    ) -> List[Message]:
        if not self.connection.connected:
            raise ConnectionError("WebSocket not connected")
        if from_time is None:
            from_time = int(datetime.now().timestamp() * 1000)
        req_data = self.connection.request_builder.get_chat_messages(
            chat_id, from_time, forward, backward
        )
        response = await self.connection.send_and_receive(req_data)
        if response.get("opcode") != Opcode.GET_MESSAGES or response.get("cmd") != 1:
            raise InvalidResponseError("Invalid messages response")

        await self._manage_chat_subscription(chat_id)

        return [
            parse_message(message_data, chat_id)
            for message_data in response["payload"].get("messages", [])
        ]

    async def get_video_link(self, video_attachment: VideoAttachment, message: Message) -> str:
        if not self.connection.connected:
            raise ConnectionError("WebSocket not connected")
        req_data = self.connection.request_builder.get_video_link(
            video_attachment.video_id, message.chat_id, message.id
        )
        response = await self.connection.send_and_receive(req_data)
        if response.get("opcode") != Opcode.GET_VIDEO.value or response.get("cmd") != 1:
            raise InvalidResponseError("Invalid file link response")
        url = response["payload"].get("MP4_1080") or response["payload"].get("MP4_720") or response["payload"].get(
            "MP4_480") or response["payload"].get("MP4_360") or response["payload"].get("MP4_240") or response[
                  "payload"].get("MP4_144")
        if not url:
            raise InvalidResponseError("No URL in file link response")
        return url

    async def get_file_link(self, file_attachment: FileAttachment, message: Message) -> str:
        if not self.connection.connected:
            raise ConnectionError("WebSocket not connected")
        req_data = self.connection.request_builder.get_file_link(
            file_attachment.file_id, message.chat_id, message.id
        )
        response = await self.connection.send_and_receive(req_data)
        if response.get("opcode") != Opcode.GET_FILE.value or response.get("cmd") != 1:
            raise InvalidResponseError("Invalid file link response")
        url = response["payload"].get("url")
        if not url:
            raise InvalidResponseError("No URL in file link response")
        return url

    async def _manage_chat_subscription(self, chat_id: int):
        if self.current_subscribed_chat_id == chat_id:
            return

        if self.current_subscribed_chat_id is not None:
            req_unsub = self.connection.request_builder.subscribe_to_chat(
                self.current_subscribed_chat_id, subscribe=False
            )
            await self.connection.send(req_unsub)

        req_sub = self.connection.request_builder.subscribe_to_chat(chat_id, subscribe=True)
        await self.connection.send(req_sub)

        self.current_subscribed_chat_id = chat_id

    async def subscribe_to_chat(self, chat_id: int):
        if not self.connection.connected:
            raise ConnectionError("WebSocket not connected")
        await self._manage_chat_subscription(chat_id)

    async def unsubscribe_from_chat(self, chat_id: int):
        if not self.connection.connected:
            raise ConnectionError("WebSocket not connected")
        if self.current_subscribed_chat_id == chat_id:
            req = self.connection.request_builder.subscribe_to_chat(chat_id, subscribe=False)
            await self.connection.send(req)
            self.current_subscribed_chat_id = None

    async def is_alive(self) -> bool:
        return self.connection.connected and self.me is not None and self._running

    async def close(self):
        if self.connection.connected:
            await self.connection.close()
        self.disconnection_time = datetime.now()

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.stop()

    @property
    def is_running(self) -> bool:
        return self._running
