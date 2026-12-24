from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any, Dict, Optional

from .config import Config, UserAgent
from .enums import Opcode
from .errors import InvalidResponseError, LoginExpiredError, PasswordRequiredError, RegistrationRequiredError, ServerError
from .transport import Connection, Frame
from .types import Credentials, PasswordChallenge, QrCode, SentCode
from .versions import update_app_version

CAPTCHA_UNAVAILABLE = "captcha.create-session-failed"
CALL_CONFIRMED = 2
CALL_EXPIRED = 3


class Auth:
    def __init__(
        self,
        device_id: Optional[str] = None,
        user_agent: Optional[UserAgent] = None,
        proxy: Optional[str] = None,
        auto_update_version: bool = True,
    ) -> None:
        self.device_id = device_id or str(uuid.uuid4())
        self.config = Config(
            token="",
            device_id=self.device_id,
            user_agent=user_agent or UserAgent(),
            proxy=proxy,
            auto_update_version=auto_update_version,
        )
        self._connection = Connection(self.config, self._handle_frame, self._handle_close)

    async def __aenter__(self) -> "Auth":
        await self.start()
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.stop()

    async def start(self) -> None:
        if self._connection.connected:
            return
        if self.config.auto_update_version:
            await update_app_version(self.config.user_agent, self.config.proxy)
        try:
            await self._connection.connect()
            await self._connection.init()
        except BaseException:
            await self._connection.close()
            raise

    async def stop(self) -> None:
        await self._connection.close()

    async def _handle_frame(self, frame: Frame) -> None:
        pass

    async def _handle_close(self, reason: str) -> None:
        pass

    async def _request(self, opcode: Opcode, payload: Any = None) -> Dict[str, Any]:
        result = await self._connection.request(opcode, payload)
        return result if isinstance(result, dict) else {}

    def _finish(self, payload: Dict[str, Any]) -> Credentials:
        tokens = payload.get("tokenAttrs") or {}
        login = tokens.get("LOGIN") or {}
        if login.get("token"):
            return Credentials(token=login["token"], device_id=self.device_id)
        if payload.get("passwordChallenge"):
            raise PasswordRequiredError(PasswordChallenge.parse(payload["passwordChallenge"]))
        register = tokens.get("REGISTER") or {}
        if register.get("token"):
            raise RegistrationRequiredError(register["token"])
        raise InvalidResponseError("no token in response")

    async def create_qr(self) -> QrCode:
        return QrCode.parse(await self._request(Opcode.CREATE_QR))

    async def wait_qr(self, qr: QrCode) -> Credentials:
        deadline = time.monotonic() + qr.ttl
        while True:
            payload = await self._request(Opcode.GET_QR_STATUS, {"trackId": qr.track_id})
            status = payload.get("status") or {}
            if status.get("loginAvailable"):
                return self._finish(await self._request(Opcode.AUTH_QR, {"trackId": qr.track_id}))
            if time.monotonic() >= deadline:
                raise LoginExpiredError("the QR code has expired")
            await asyncio.sleep(max(qr.polling_interval, 1.0))

    async def get_captcha_link(self, phone: str) -> Optional[str]:
        try:
            payload = await self._request(Opcode.GET_CAPTCHA, {"source": "auth", "identifier": phone})
        except ServerError as error:
            if error.code == CAPTCHA_UNAVAILABLE:
                return None
            raise
        return payload.get("link") or None

    async def request_code(
        self,
        phone: str,
        captcha_token: Optional[str] = None,
        *,
        resend: bool = False,
    ) -> SentCode:
        request: Dict[str, Any] = {
            "phone": phone,
            "type": "RESEND" if resend else "START_AUTH",
            "language": self.config.user_agent.locale,
        }
        if captcha_token is not None:
            request["captchaToken"] = captcha_token
        return SentCode.parse(await self._request(Opcode.AUTH_REQUEST, request))

    async def check_code(self, sent_code: SentCode, code: str) -> Credentials:
        request = {"token": sent_code.token, "verifyCode": code, "authTokenType": "CHECK_CODE"}
        return self._finish(await self._request(Opcode.AUTH_CONFIRM, request))

    async def get_call_number(self, sent_code: SentCode) -> str:
        while True:
            payload = await self._get_call_status(sent_code)
            if payload.get("callNumber"):
                return str(payload["callNumber"])
            await asyncio.sleep(max(sent_code.polling_interval, 1.0))

    async def wait_call(self, sent_code: SentCode) -> Credentials:
        while True:
            payload = await self._get_call_status(sent_code)
            if payload.get("status") == CALL_CONFIRMED:
                return self._finish(await self._request(Opcode.AUTH_QR, {"trackId": sent_code.call_track_id}))
            await asyncio.sleep(max(sent_code.polling_interval, 1.0))

    async def _get_call_status(self, sent_code: SentCode) -> Dict[str, Any]:
        if sent_code.call_track_id is None:
            raise ValueError("this code is not confirmed by a call")
        payload = await self._request(Opcode.GET_CALL_STATUS, {"trackId": sent_code.call_track_id})
        if payload.get("status") == CALL_EXPIRED:
            raise LoginExpiredError("the time for the call has expired")
        return payload

    async def check_password(self, challenge: PasswordChallenge, password: str) -> Credentials:
        request = {"trackId": challenge.track_id, "password": password}
        return self._finish(await self._request(Opcode.AUTH_PASSWORD, request))

    async def register(self, token: str, first_name: str, last_name: Optional[str] = None) -> Credentials:
        request: Dict[str, Any] = {"token": token, "tokenType": "REGISTER", "firstName": first_name}
        if last_name:
            request["lastName"] = last_name
        payload = await self._request(Opcode.REGISTER, request)
        if not payload.get("token"):
            raise InvalidResponseError("no token in response")
        return Credentials(token=payload["token"], device_id=self.device_id)
