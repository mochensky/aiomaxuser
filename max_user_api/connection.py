import asyncio
import json
import logging
from datetime import datetime
from typing import Optional, Dict

import websockets

from . import enums
from .config import Config
from .enums import WebSocketPayload
from .exceptions import (
    ConnectionError,
    InvalidUserAgentError,
    TimeoutError,
    InvalidResponseError,
    InvalidTokenError,
)
from .parsers import parse_profile, parse_chats
from .request.builder import RequestBuilder


class Connection:
    def __init__(self, config: Config, client=None):
        self.config = config
        self.client = client
        self.websocket: Optional[websockets.ClientConnection] = None
        self.connected = False
        self.request_builder = RequestBuilder(config)
        self._message_queue: asyncio.Queue[WebSocketPayload] = asyncio.Queue()
        self._response_futures: Dict[int, asyncio.Future] = {}
        self._ping_task: Optional[asyncio.Task] = None
        self._reconnect_attempts = 0
        self._current_delay = config.reconnect_delay
        self._max_backoff_delay = 60.0
        self._manual_stop = False
        self._performing_reconnect = False
        self._reconnect_lock = asyncio.Lock()
        self._receiver_task: Optional[asyncio.Task] = None

        logging.getLogger('websockets').setLevel(logging.CRITICAL)
        logging.getLogger('websockets.protocol').setLevel(logging.CRITICAL)

    async def connect(self):
        if self.connected:
            return

        if not self.config.user_agent.user_agent:
            raise InvalidUserAgentError("User agent cannot be empty")

        if self._receiver_task and not self._receiver_task.done():
            self._receiver_task.cancel()
            try:
                await self._receiver_task
            except asyncio.CancelledError:
                pass
        self._receiver_task = asyncio.create_task(self._background_receiver())

        headers = {
            "User-Agent": self.config.user_agent.user_agent,
            "Accept": "*/*",
            "Accept-Language": f"{self.config.user_agent.device_locale};q=0.5",
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Sec-WebSocket-Version": "13",
            "Origin": "https://web.max.ru",
            "Sec-WebSocket-Extensions": "permessage-deflate",
            "Connection": "keep-alive, Upgrade",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "websocket",
            "Sec-Fetch-Site": "cross-site",
            "Pragma": "no-cache",
            "Cache-Control": "no-cache",
            "Upgrade": "websocket",
        }
        try:
            self.websocket = await websockets.connect(
                enums.WEBSOCKET_URL,
                extra_headers=headers
            )
            self.connected = True
            self._reconnect_attempts = 0
            self._current_delay = self.config.reconnect_delay
            task = asyncio.create_task(self._background_receiver())

            if self._ping_task:
                self._ping_task.cancel()
                try:
                    await self._ping_task
                except asyncio.CancelledError:
                    pass
                self._ping_task = None

            await self._send_init()
            self._ping_task = asyncio.create_task(self._send_pings())

            if self._performing_reconnect and self.client:
                for handler in self.client._after_reconnect_handlers:
                    await handler()
                self._performing_reconnect = False
        except asyncio.TimeoutError:
            await self._handle_reconnect("Connection timeout")
            raise TimeoutError("Connection timeout")
        except Exception as e:
            await self._handle_reconnect(f"Failed to connect: {str(e)}")
            raise ConnectionError(f"Failed to connect to WebSocket: {str(e)}")

    async def _handle_reconnect(self, reason: str):
        if self._manual_stop:
            self._manual_stop = False
            self.connected = False
            return

        if not self.config.auto_reconnect:
            self.connected = False
            return

        if self._performing_reconnect:
            if self.config.debug:
                print("Reconnect already in progress, skipping duplicate call")
            return

        self._performing_reconnect = True

        try:
            if self.client:
                for handler in self.client._disconnected_handlers:
                    await handler(reason)
                for handler in self.client._before_reconnect_handlers:
                    await handler(reason)

            self._reconnect_attempts += 1
            if self.config.debug:
                print(f"Reconnect attempt #{self._reconnect_attempts} due to: {reason}")

            if self._reconnect_attempts == 1 and self.config.immediate_reconnect:
                delay = 0
            else:
                delay = min(self._current_delay, self._max_backoff_delay)
                self._current_delay = min(self._current_delay * 2, self._max_backoff_delay)

            if delay > 0:
                await asyncio.sleep(delay)

            if self.websocket:
                try:
                    await self.websocket.close()
                except:
                    pass

            if self._ping_task:
                self._ping_task.cancel()
                try:
                    await self._ping_task
                except asyncio.CancelledError:
                    pass
                self._ping_task = None

            if self._receiver_task:
                self._receiver_task.cancel()
                try:
                    await self._receiver_task
                except asyncio.CancelledError:
                    pass
                self._receiver_task = None

            self.connected = False

            while True:
                try:
                    await self.connect()
                    if self.client:
                        response = await self.authenticate()
                        self.client.me = parse_profile(response["payload"])
                        self.client.chats = parse_chats(response["payload"].get("chats", []))
                        self.client.connection_time = datetime.now()
                    break

                except Exception as e:
                    if self.config.debug:
                        print(f"Reconnect failed: {str(e)}. Retrying...")

                    delay = min(delay * 1.5, self._max_backoff_delay)
                    await asyncio.sleep(delay)
        finally:
            self._performing_reconnect = False

    async def _background_receiver(self):
        while self.connected:
            try:
                data = await self.websocket.recv()

                await self._call_from_websocket_handlers(data)

                if self.config.debug:
                    print(f"↓ debug: {data}")

                parsed = json.loads(data)
                if parsed.get("cmd") == 1 and "seq" in parsed:
                    seq = parsed["seq"]
                    if seq in self._response_futures:
                        future = self._response_futures[seq]
                        if not future.done():
                            future.set_result(parsed)
                await self._message_queue.put(parsed)

            except websockets.ConnectionClosed:
                await self._handle_reconnect("WebSocket connection closed")
                break

            except Exception as e:
                if self.connected:
                    await self._handle_reconnect(f"Receiver error: {str(e)}")
                    break

    async def _call_from_websocket_handlers(self, data: str):
        if self.client and self.client._from_websocket_handlers:
            for handler in self.client._from_websocket_handlers:
                await handler(data)

    async def _send_init(self):
        init_data = self.request_builder.init()
        response = await self.send_and_receive(init_data, timeout=10)
        if response.get("opcode") != 6 or response.get("cmd") != 1:
            raise InvalidResponseError("Invalid initialization response")

    async def authenticate(self, chats_count: int = 40) -> WebSocketPayload:
        if not self.connected:
            raise ConnectionError("WebSocket not connected")
        try:
            auth_data = self.request_builder.authenticate(chats_count)
            response = await self.send_and_receive(auth_data, timeout=10)

            if response.get("opcode") != 19 or response.get("cmd") != 1:
                raise InvalidResponseError("Authentication failed: invalid response")

            if "profile" not in response.get("payload", {}):
                raise InvalidTokenError("Authentication failed: invalid token or no profile data")
            return response
        except asyncio.TimeoutError:
            raise TimeoutError("Authentication timeout")
        except Exception as e:
            raise InvalidTokenError(f"Authentication failed: {str(e)}")

    async def _send_pings(self):
        await asyncio.sleep(30)
        while self.connected:
            try:
                ping_data = self.request_builder.ping()
                await self.send(ping_data)
                await asyncio.sleep(30)
            except:
                break

    async def send(self, data: WebSocketPayload):
        if not self.connected:
            raise ConnectionError("WebSocket not connected")

        await self._call_to_websocket_handlers(json.dumps(data))

        if self.config.debug:
            print(f"↑ debug: {data}")

        await self.websocket.send(json.dumps(data))

    async def _call_to_websocket_handlers(self, data_str: str):
        if self.client and self.client._to_websocket_handlers:
            for handler in self.client._to_websocket_handlers:
                await handler(data_str)

    async def receive(self) -> WebSocketPayload:
        if not self.connected:
            raise ConnectionError("WebSocket not connected")
        return await self._message_queue.get()

    async def send_and_receive(self, data: WebSocketPayload, timeout: float = 10.0) -> WebSocketPayload:
        if not self.connected:
            raise ConnectionError("WebSocket not connected")

        await self._call_to_websocket_handlers(json.dumps(data))

        if self.config.debug:
            print(f"↑ debug: {data}")

        seq = data["seq"]
        loop = asyncio.get_event_loop()
        future = loop.create_future()
        self._response_futures[seq] = future
        await self.websocket.send(json.dumps(data))

        try:
            response = await asyncio.wait_for(future, timeout=timeout)
            del self._response_futures[seq]
            return response
        except asyncio.TimeoutError:
            if seq in self._response_futures:
                del self._response_futures[seq]
            raise TimeoutError("Request timeout")
        except Exception as e:
            if seq in self._response_futures:
                del self._response_futures[seq]
            raise ConnectionError(f"Send/receive error: {str(e)}")

    async def close(self):
        self._manual_stop = True

        if self.websocket and self.connected:
            await self.websocket.close()
            self.connected = False
            self.request_builder.seq = 0

        if self._ping_task:
            self._ping_task.cancel()
            try:
                await self._ping_task
            except asyncio.CancelledError:
                pass

        while not self._message_queue.empty():
            try:
                self._message_queue.get_nowait()
            except asyncio.QueueEmpty:
                break

        self._response_futures.clear()
        self._reconnect_attempts = 0
        self._current_delay = self.config.reconnect_delay
        self._performing_reconnect = False
