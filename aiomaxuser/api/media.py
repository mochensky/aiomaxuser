from __future__ import annotations

import asyncio
import logging
import mimetypes
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, AsyncIterator, BinaryIO, Dict, Iterable, List, Optional, Union
from urllib.parse import quote

import httpx

from ..enums import AttachmentType, Opcode, TranscriptionStatus
from ..errors import InvalidResponseError, UploadError
from ..transport import Int64
from ..types import Attachment, AudioAttachment, FileAttachment, PhotoAttachment, Transcription, VideoAttachment

if TYPE_CHECKING:
    from ..client import Client

FileInput = Union[str, "os.PathLike[str]", bytes, BinaryIO]

logger = logging.getLogger("aiomaxuser.media")

ATTACH_READY_TIMEOUT = 300.0
CHUNK_SIZE = 256 * 1024
TRANSCRIPTION_INTERVAL = 2.0
UPLOAD_VIDEO_MESSAGE = 1
UPLOAD_VOICE = 2
UPLOAD_STORY = 3
AUDIO_FORMATS = ("mp3", "m4a", "opus")
VIDEO_QUALITIES = ("MP4_1440", "MP4_1080", "MP4_720", "MP4_480", "MP4_360", "MP4_240", "MP4_144")


@dataclass
class _Source:
    name: str
    content_type: str
    size: int
    stream: BinaryIO
    close: bool

    async def read(self) -> bytes:
        return await asyncio.to_thread(self.stream.read)

    async def chunks(self) -> AsyncIterator[bytes]:
        while True:
            chunk = await asyncio.to_thread(self.stream.read, CHUNK_SIZE)
            if not chunk:
                return
            yield chunk

    def finish(self) -> None:
        if self.close:
            self.stream.close()


def _open_source(file: FileInput, name: Optional[str], default_name: str) -> _Source:
    if isinstance(file, (str, os.PathLike)):
        path = Path(file)
        stream: BinaryIO = path.open("rb")
        size = path.stat().st_size
        name = name or path.name
        close = True
    elif isinstance(file, bytes):
        from io import BytesIO

        stream = BytesIO(file)
        size = len(file)
        close = True
    else:
        stream = file
        position = stream.tell()
        stream.seek(0, os.SEEK_END)
        size = stream.tell() - position
        stream.seek(position)
        name = name or Path(getattr(file, "name", "") or default_name).name
        close = False
    name = name or default_name
    content_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
    return _Source(name=name, content_type=content_type, size=size, stream=stream, close=close)


class MediaMixin:
    def _http_client(self: "Client", timeout: float) -> httpx.AsyncClient:
        user_agent = self.config.user_agent
        headers = {
            "Accept": "*/*",
            "Origin": "https://web.max.ru",
            "Referer": "https://web.max.ru/",
            "User-Agent": user_agent.user_agent,
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "cross-site",
        }
        if user_agent.accept_language:
            headers["Accept-Language"] = user_agent.accept_language
        if user_agent.sec_ch_ua:
            headers["sec-ch-ua"] = user_agent.sec_ch_ua
            headers["sec-ch-ua-mobile"] = "?0"
        if user_agent.sec_ch_ua_platform:
            headers["sec-ch-ua-platform"] = user_agent.sec_ch_ua_platform
        return httpx.AsyncClient(headers=headers, proxy=self.config.proxy, timeout=timeout, follow_redirects=True)

    def _upload_timeout(self: "Client", size: int) -> float:
        return 600.0 + size / (256 * 1024)

    async def _upload_info(self: "Client", opcode: Opcode, **fields: Any) -> Dict[str, Any]:
        payload = await self._request(opcode, {"count": 1, **fields})
        info = payload.get("info")
        if not isinstance(info, list) or not info or not isinstance(info[0], dict):
            raise InvalidResponseError("no upload info in response")
        return info[0]

    async def _upload_raw(self: "Client", source: _Source, url: str, key: str) -> None:
        ready = self._wait_attach(key)
        filename = quote(source.name, safe="!'()*-._~")
        headers = {
            "Content-Type": source.content_type,
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Range": f"bytes 0-{max(source.size - 1, 0)}/{source.size}",
            "Content-Length": str(source.size),
        }
        try:
            async with self._http_client(self._upload_timeout(source.size)) as http:
                response = await http.post(url, content=source.chunks(), headers=headers)
            self._check_upload(response)
            done, _ = await asyncio.wait([ready], timeout=ATTACH_READY_TIMEOUT)
            if not done:
                logger.warning("MAX did not confirm processing of %s, using it anyway", key)
            elif ready.result():
                raise UploadError(f"MAX failed to process the file: {ready.result()}")
        finally:
            self._attach_waiters.pop(key, None)

    @staticmethod
    def _check_upload(response: httpx.Response) -> None:
        text = response.text.strip()
        if response.status_code not in (200, 201):
            raise UploadError(f"upload failed with HTTP {response.status_code}: {text}")
        if "error_code" in text or "error_msg" in text:
            raise UploadError(f"upload failed: {text}")

    def _wait_attach(self: "Client", key: str) -> "asyncio.Future[Optional[str]]":
        future: asyncio.Future[Optional[str]] = asyncio.get_running_loop().create_future()
        self._attach_waiters[key] = future
        return future

    def _handle_attach_ready(self: "Client", payload: Dict[str, Any]) -> None:
        for kind in ("file", "video", "audio"):
            value = payload.get(f"{kind}Id")
            if value is None:
                continue
            future = self._attach_waiters.pop(f"{kind}:{value}", None)
            if future is not None and not future.done():
                future.set_result(str(payload["error"]) if payload.get("error") else None)

    async def upload_photo(self: "Client", file: FileInput, name: Optional[str] = None) -> PhotoAttachment:
        return await self._upload_photo(file, name)

    async def _upload_photo(self: "Client", file: FileInput, name: Optional[str], **fields: Any) -> PhotoAttachment:
        source = _open_source(file, name, "photo.jpg")
        try:
            payload = await self._request(Opcode.PHOTO_UPLOAD, {"count": 1, **fields})
            url = payload.get("url")
            if not isinstance(url, str):
                raise InvalidResponseError("no URL in photo upload response")
            data = await source.read()
            async with self._http_client(self._upload_timeout(len(data))) as http:
                response = await http.post(url, files={"file": (source.name, data, source.content_type)})
        finally:
            source.finish()
        self._check_upload(response)
        photos = response.json().get("photos") or {}
        token = next((photo.get("token") for photo in photos.values() if isinstance(photo, dict) and photo.get("token")), None)
        if not token:
            raise UploadError("no token in photo upload response")
        return PhotoAttachment(type=AttachmentType.PHOTO, token=token)

    async def upload_video(self: "Client", file: FileInput, name: Optional[str] = None) -> VideoAttachment:
        return await self._upload_video(file, name)

    async def _upload_video(self: "Client", file: FileInput, name: Optional[str], **fields: Any) -> VideoAttachment:
        source = _open_source(file, name, "video.mp4")
        try:
            info = await self._upload_info(Opcode.VIDEO_UPLOAD, **fields)
            video_id = int(info.get("videoId") or 0)
            if not video_id or not info.get("url"):
                raise InvalidResponseError("invalid video upload info")
            await self._upload_raw(source, info["url"], f"video:{video_id}")
        finally:
            source.finish()
        return VideoAttachment(type=AttachmentType.VIDEO, video_id=video_id, token=str(info.get("token") or ""))

    async def upload_video_message(
        self: "Client",
        file: FileInput,
        duration: float,
        name: Optional[str] = None,
        *,
        wave: Optional[bytes] = None,
    ) -> VideoAttachment:
        video = await self._upload_video(file, name, type=UPLOAD_VIDEO_MESSAGE, uploaderType=0)
        video.is_message = True
        video.duration = int(duration * 1000)
        video.wave = wave
        return video

    async def upload_voice(
        self: "Client",
        file: FileInput,
        duration: float,
        name: Optional[str] = None,
        *,
        wave: Optional[bytes] = None,
    ) -> AudioAttachment:
        source = _open_source(file, name, "voice.ogg")
        try:
            info = await self._upload_info(Opcode.VIDEO_UPLOAD, type=UPLOAD_VOICE, uploaderType=0)
            audio_id = int(info.get("videoId") or 0)
            if not audio_id or not info.get("url"):
                raise InvalidResponseError("invalid voice upload info")
            await self._upload_raw(source, info["url"], f"audio:{audio_id}")
        finally:
            source.finish()
        return AudioAttachment(
            type=AttachmentType.AUDIO,
            audio_id=audio_id,
            token=str(info.get("token") or ""),
            duration=max(int(duration * 1000), 1000),
            wave=wave,
        )

    async def upload_file(self: "Client", file: FileInput, name: Optional[str] = None) -> FileAttachment:
        source = _open_source(file, name, "file")
        try:
            info = await self._upload_info(Opcode.FILE_UPLOAD)
            file_id = int(info.get("fileId") or 0)
            if not file_id or not info.get("url"):
                raise InvalidResponseError("invalid file upload info")
            await self._upload_raw(source, info["url"], f"file:{file_id}")
        finally:
            source.finish()
        return FileAttachment(
            type=AttachmentType.FILE,
            file_id=file_id,
            name=source.name,
            size=source.size,
            token=str(info.get("token") or ""),
        )

    async def upload(self: "Client", file: FileInput, name: Optional[str] = None) -> Attachment:
        guess = name or (str(file) if isinstance(file, (str, os.PathLike)) else getattr(file, "name", "") or "")
        content_type = mimetypes.guess_type(str(guess))[0] or ""
        if content_type in ("image/jpeg", "image/png", "image/webp", "image/gif", "image/bmp"):
            return await self.upload_photo(file, name)
        if content_type.startswith("video/"):
            return await self.upload_video(file, name)
        return await self.upload_file(file, name)

    async def get_video_urls(
        self: "Client",
        chat_id: int,
        message_id: int,
        video: VideoAttachment,
        *,
        post_id: Optional[int] = None,
    ) -> Dict[str, str]:
        request: Dict[str, Any] = {"videoId": Int64(video.video_id)}
        if video.token:
            request["token"] = video.token
        request["chatId"] = Int64(chat_id)
        request["messageId"] = Int64(message_id)
        if post_id is not None:
            request["postId"] = Int64(post_id)
        payload = await self._request(Opcode.GET_VIDEO, request)
        return {key: value for key, value in payload.items() if isinstance(value, str)}

    async def get_video_url(
        self: "Client",
        chat_id: int,
        message_id: int,
        video: VideoAttachment,
        *,
        post_id: Optional[int] = None,
    ) -> str:
        urls = await self.get_video_urls(chat_id, message_id, video, post_id=post_id)
        for quality in VIDEO_QUALITIES:
            if urls.get(quality):
                return urls[quality]
        raise InvalidResponseError("no MP4 URL in video response")

    async def get_file_url(
        self: "Client",
        chat_id: int,
        message_id: int,
        file: FileAttachment,
        *,
        post_id: Optional[int] = None,
    ) -> str:
        request: Dict[str, Any] = {
            "fileId": Int64(file.file_id),
            "chatId": Int64(chat_id),
            "messageId": Int64(message_id),
        }
        if post_id is not None:
            request["postId"] = Int64(post_id)
        payload = await self._request(Opcode.GET_FILE, request)
        url = payload.get("url")
        if not isinstance(url, str) or not url:
            raise InvalidResponseError("no URL in file response")
        return url

    async def get_audio_urls(self: "Client", chat_id: int, message_id: int, audio: AudioAttachment) -> Dict[str, str]:
        request: Dict[str, Any] = {
            "audioId": Int64(audio.audio_id),
            "chatId": Int64(chat_id),
            "messageId": Int64(message_id),
        }
        if audio.token:
            request["token"] = audio.token
        payload = await self._request(Opcode.GET_AUDIO, request)
        return {key: value for key, value in payload.items() if isinstance(value, str)}

    async def get_audio_url(self: "Client", chat_id: int, message_id: int, audio: AudioAttachment) -> str:
        if audio.url:
            return audio.url
        urls = await self.get_audio_urls(chat_id, message_id, audio)
        for audio_format in AUDIO_FORMATS:
            if urls.get(audio_format):
                return urls[audio_format]
        raise InvalidResponseError("no URL in audio response")

    async def get_photos(
        self: "Client",
        chat_id: int,
        message_id: int,
        photo_ids: Iterable[int],
        *,
        post_id: Optional[int] = None,
    ) -> List[PhotoAttachment]:
        media: Dict[str, Any] = {
            "photoIds": [Int64(photo_id) for photo_id in photo_ids],
            "chatId": Int64(chat_id),
            "messageId": Int64(message_id),
        }
        if post_id is not None:
            media["postId"] = Int64(post_id)
        payload = await self._request(Opcode.GET_PHOTOS, {"media": [media]})
        return [PhotoAttachment.from_dict(data) for data in payload.get("media") or []]

    async def transcribe(
        self: "Client",
        chat_id: int,
        message_id: int,
        media: Union[AudioAttachment, VideoAttachment],
        timeout: float = 60.0,
    ) -> Transcription:
        media_id = media.video_id if isinstance(media, VideoAttachment) else media.audio_id
        request = {"mediaId": Int64(media_id), "messageId": Int64(message_id), "chatId": Int64(chat_id)}
        deadline = time.monotonic() + timeout
        while True:
            payload = await self._request(Opcode.TRANSCRIBE, request)
            transcription = Transcription.parse(
                {**payload, "mediaId": media_id, "messageId": message_id, "chatId": chat_id}
            )
            finished = transcription.status in (TranscriptionStatus.SUCCESS, TranscriptionStatus.FAILED)
            if finished or time.monotonic() + TRANSCRIPTION_INTERVAL > deadline:
                return transcription
            await asyncio.sleep(TRANSCRIPTION_INTERVAL)

    async def get_attachment_url(
        self: "Client",
        chat_id: int,
        message_id: int,
        attachment: Attachment,
        *,
        post_id: Optional[int] = None,
    ) -> str:
        if isinstance(attachment, PhotoAttachment):
            return attachment.url
        if isinstance(attachment, VideoAttachment):
            return await self.get_video_url(chat_id, message_id, attachment, post_id=post_id)
        if isinstance(attachment, FileAttachment):
            return await self.get_file_url(chat_id, message_id, attachment, post_id=post_id)
        if isinstance(attachment, AudioAttachment):
            return await self.get_audio_url(chat_id, message_id, attachment)
        url = getattr(attachment, "url", "")
        if url:
            return url
        raise ValueError(f"attachment of type {attachment.type.value} cannot be downloaded")

    async def download(
        self: "Client",
        url: str,
        destination: Union[str, "os.PathLike[str]", None] = None,
    ) -> Union[bytes, Path]:
        async with self._http_client(self._upload_timeout(0)) as http:
            async with http.stream("GET", url) as response:
                if response.status_code not in (200, 206):
                    raise InvalidResponseError(f"download failed with HTTP {response.status_code}")
                if destination is None:
                    return await response.aread()
                path = Path(destination)
                with path.open("wb") as output:
                    async for chunk in response.aiter_bytes(CHUNK_SIZE):
                        await asyncio.to_thread(output.write, chunk)
                return path

    async def download_attachment(
        self: "Client",
        chat_id: int,
        message_id: int,
        attachment: Attachment,
        destination: Union[str, "os.PathLike[str]", None] = None,
        *,
        post_id: Optional[int] = None,
    ) -> Union[bytes, Path]:
        url = await self.get_attachment_url(chat_id, message_id, attachment, post_id=post_id)
        return await self.download(url, destination)
