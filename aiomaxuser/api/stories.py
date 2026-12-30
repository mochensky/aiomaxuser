from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncIterator, Dict, Iterable, List, Optional, Union

from ..enums import ChatType, Opcode
from ..transport import Int64
from ..types import PhotoAttachment, StoriesFeed, Story, StoryOwner, StoryViewer, VideoAttachment
from .media import UPLOAD_STORY

if TYPE_CHECKING:
    from ..client import Client
    from .media import FileInput

OWNER_USER = 0
OWNER_CHAT = 1
OWNER_CHANNEL = 2
PHOTO_UPLOAD_STORY = 1
VISIBLE_FOR_ALL = 1
VISIBLE_FOR_CONTACTS = 2


class StoriesMixin:
    async def _story_owner(self: "Client", owner_id: int) -> Dict[str, Any]:
        owner_type = OWNER_USER
        if owner_id < 0:
            chat = await self.get_chat(owner_id)
            is_channel = chat is not None and chat.type == ChatType.CHANNEL
            owner_type = OWNER_CHANNEL if is_channel else OWNER_CHAT
        return {"type": owner_type, "ownerId": Int64(owner_id)}

    async def get_stories_feed(self: "Client", limit: int = 15, cursor: Optional[str] = None) -> StoriesFeed:
        payload = await self._request(Opcode.GET_STORIES_FEED, {"cursor": cursor or "0", "count": limit})
        return StoriesFeed(
            owners=[StoryOwner.parse(data) for data in payload.get("storiesPreviews") or []],
            cursor=payload.get("cursor"),
        )

    async def get_stories(self: "Client", owner_id: int, limit: int = 15, marker: int = 0) -> List[Story]:
        payload = await self._request(
            Opcode.GET_STORIES,
            {"owner": await self._story_owner(owner_id), "marker": marker, "count": limit},
        )
        return [Story.parse(data) for data in payload.get("stories") or []]

    async def iter_stories(self: "Client", owner_id: int, *, page_size: int = 15) -> AsyncIterator[Story]:
        request = {"owner": await self._story_owner(owner_id), "marker": 0, "count": page_size}
        async for data in self._iter_pages(Opcode.GET_STORIES, request, "stories"):
            yield Story.parse(data)

    async def get_stories_by_id(self: "Client", owner_id: int, story_ids: Iterable[int]) -> List[Story]:
        payload = await self._request(
            Opcode.GET_STORIES_BY_ID,
            {"owner": await self._story_owner(owner_id), "storyIds": [Int64(story_id) for story_id in story_ids]},
        )
        return [Story.parse(data) for data in payload.get("stories") or []]

    async def get_story_owners(self: "Client", owner_ids: Iterable[int]) -> List[StoryOwner]:
        payload = await self._request(
            Opcode.GET_STORY_OWNERS,
            {"owners": [await self._story_owner(owner_id) for owner_id in owner_ids]},
        )
        return [StoryOwner.parse(data) for data in payload.get("storiesPreviews") or []]

    async def upload_story_photo(self: "Client", file: "FileInput", name: Optional[str] = None) -> PhotoAttachment:
        return await self._upload_photo(file, name, type=PHOTO_UPLOAD_STORY)

    async def upload_story_video(self: "Client", file: "FileInput", name: Optional[str] = None) -> VideoAttachment:
        return await self._upload_video(file, name, type=UPLOAD_STORY)

    async def send_story(
        self: "Client",
        media: Union[PhotoAttachment, VideoAttachment],
        *,
        hours: int = 24,
        contacts_only: bool = False,
    ) -> Story:
        if isinstance(media, VideoAttachment):
            data = {"_type": "VIDEO", "token": media.token}
        else:
            data = {"_type": "PHOTO", "photoToken": media.token}
        story = {
            "cid": Int64(self._next_cid()),
            "media": data,
            "settings": VISIBLE_FOR_CONTACTS if contacts_only else VISIBLE_FOR_ALL,
            "expiration": hours * 3600 * 1000,
        }
        payload = await self._request(Opcode.SEND_STORY, {"stories": [story]})
        return Story.parse(next(iter(payload.get("stories") or []), None))

    async def delete_stories(self: "Client", story_ids: Iterable[int]) -> None:
        await self._request(Opcode.DELETE_STORIES, {"storyIds": [Int64(story_id) for story_id in story_ids]})

    async def read_story(self: "Client", owner_id: int, story_id: int) -> None:
        await self._request(
            Opcode.READ_STORY,
            {"owner": await self._story_owner(owner_id), "storyId": Int64(story_id)},
        )

    async def react_story(self: "Client", owner_id: int, story_id: int, reaction: Optional[str]) -> None:
        request: Dict[str, Any] = {"owner": await self._story_owner(owner_id), "storyId": Int64(story_id)}
        if reaction is not None:
            request["reaction"] = {"reactionType": 0, "id": reaction}
        await self._request(Opcode.REACT_STORY, request)

    async def get_story_viewers(self: "Client", story_id: int, *, reacted_only: bool = False) -> List[StoryViewer]:
        viewers: List[StoryViewer] = []
        marker = 0
        while True:
            payload = await self._request(
                Opcode.GET_STORY_VIEWERS,
                {"storyId": Int64(story_id), "marker": Int64(marker), "filter": int(reacted_only)},
            )
            viewers += [StoryViewer.parse(data) for data in payload.get("storyDetailedStats") or []]
            next_marker = int(payload.get("marker") or 0)
            if not next_marker or next_marker == marker:
                return viewers
            marker = next_marker
