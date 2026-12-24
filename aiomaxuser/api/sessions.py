from __future__ import annotations

from typing import TYPE_CHECKING, Any, Awaitable, Callable, Dict, List, Optional

from ..enums import Opcode
from ..types import Session, TwoFactor

if TYPE_CHECKING:
    from ..client import Client

SET_PASSWORD = 0
UPDATE_PASSWORD = 1
HINT = 3
EMAIL = 4
REMOVE_PASSWORD = 5


class SessionsMixin:
    async def get_sessions(self: "Client") -> List[Session]:
        sessions: List[Session] = []
        marker = None
        while True:
            payload = await self._request(Opcode.GET_SESSIONS, {"marker": marker} if marker else {})
            sessions += [Session.parse(data) for data in payload.get("sessions") or []]
            next_marker = payload.get("marker")
            if not next_marker or next_marker == marker:
                return sessions
            marker = next_marker

    async def terminate_other_sessions(self: "Client") -> None:
        payload = await self._request(Opcode.TERMINATE_SESSIONS, {})
        await self._set_token(payload.get("token"))

    async def approve_qr(self: "Client", link: str) -> None:
        await self._request(Opcode.APPROVE_QR, {"qrLink": link})

    async def logout(self: "Client") -> None:
        await self._request(Opcode.LOGOUT, {})
        await self.stop()

    async def _create_track(self: "Client") -> str:
        payload = await self._request(Opcode.CREATE_TRACK, {"type": 0})
        return str(payload.get("trackId") or "")

    async def _confirm_password(self: "Client", password: str) -> str:
        track_id = await self._create_track()
        payload = await self._request(Opcode.CHECK_PASSWORD, {"trackId": track_id, "password": password})
        return str(payload.get("trackId") or track_id)

    async def get_two_factor(self: "Client") -> TwoFactor:
        payload = await self._request(Opcode.GET_TWO_FACTOR, {"trackId": await self._create_track()})
        return TwoFactor.parse(payload.get("password"))

    async def _save_password(
        self: "Client",
        track_id: str,
        capabilities: List[int],
        password: str,
        hint: Optional[str],
    ) -> None:
        request: Dict[str, Any] = {"trackId": track_id, "password": password}
        if hint:
            request["hint"] = hint
        request["expectedCapabilities"] = capabilities
        await self._request(Opcode.UPDATE_TWO_FACTOR, request)

    async def _check_new_password(self: "Client", track_id: str, password: str, hint: Optional[str]) -> List[int]:
        await self._request(Opcode.CHECK_NEW_PASSWORD, {"trackId": track_id, "password": password})
        if not hint:
            return []
        await self._request(Opcode.CHECK_PASSWORD_HINT, {"trackId": track_id, "hint": hint})
        return [HINT]

    async def set_password(
        self: "Client",
        password: str,
        hint: Optional[str] = None,
        *,
        email: Optional[str] = None,
        get_email_code: Optional[Callable[[], Awaitable[str]]] = None,
    ) -> None:
        if email and get_email_code is None:
            raise ValueError("get_email_code is required to confirm the email")
        track_id = await self._create_track()
        capabilities = [SET_PASSWORD, *await self._check_new_password(track_id, password, hint)]
        if email and get_email_code is not None:
            payload = await self._request(Opcode.REQUEST_EMAIL_CODE, {"trackId": track_id, "email": email})
            track_id = str(payload.get("trackId") or track_id)
            payload = await self._request(
                Opcode.CHECK_EMAIL_CODE,
                {"trackId": track_id, "verifyCode": await get_email_code()},
            )
            track_id = str(payload.get("trackId") or track_id)
            capabilities.append(EMAIL)
        await self._save_password(track_id, capabilities, password, hint)

    async def change_password(self: "Client", password: str, new_password: str, hint: Optional[str] = None) -> None:
        track_id = await self._confirm_password(password)
        capabilities = [UPDATE_PASSWORD, *await self._check_new_password(track_id, new_password, hint)]
        await self._save_password(track_id, capabilities, new_password, hint)

    async def remove_password(self: "Client", password: str) -> None:
        track_id = await self._confirm_password(password)
        await self._request(
            Opcode.UPDATE_TWO_FACTOR,
            {"trackId": track_id, "expectedCapabilities": [REMOVE_PASSWORD], "remove2fa": True},
        )
