from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional

from ..enums import Opcode
from ..transport import Int64
from ..types import AnimatedEmoji, Sticker, StickerSearch, StickerSection, StickerSet

if TYPE_CHECKING:
    from ..client import Client


class StickersMixin:
    async def _get_sticker_assets(self: "Client", asset_type: str, ids: Iterable[int]) -> Dict[str, Any]:
        return await self._request(
            Opcode.GET_STICKERS,
            {"type": asset_type, "ids": [Int64(asset_id) for asset_id in ids]},
        )

    async def get_stickers(self: "Client", sticker_ids: Iterable[int]) -> List[Sticker]:
        payload = await self._get_sticker_assets("STICKER", sticker_ids)
        return [Sticker.parse(data) for data in payload.get("stickers") or []]

    async def get_sticker_sets(self: "Client", set_ids: Iterable[int]) -> List[StickerSet]:
        payload = await self._get_sticker_assets("STICKER_SET", set_ids)
        return [StickerSet.parse(data) for data in payload.get("stickerSets") or []]

    async def get_animated_emoji(self: "Client", emoji_ids: Iterable[int]) -> List[AnimatedEmoji]:
        payload = await self._get_sticker_assets("ANIMOJI", emoji_ids)
        return [AnimatedEmoji.parse(data) for data in payload.get("animojis") or []]

    async def get_sticker_sections(self: "Client") -> List[StickerSection]:
        sections: List[StickerSection] = []
        for section_type in ("STICKER", "FAVORITE_STICKER"):
            payload = await self._request(Opcode.GET_STICKER_SECTIONS, {"type": section_type, "sync": 0})
            sections += [StickerSection.parse(data) for data in payload.get("sections") or []]
        return sections

    async def _find_stickers(self: "Client", marker: Optional[int], **fields: Any) -> StickerSearch:
        if marker:
            fields["from"] = Int64(marker)
        payload = await self._request(Opcode.FIND_STICKERS, fields)
        return StickerSearch(
            sticker_ids=[int(sticker_id) for sticker_id in payload.get("stickers") or []],
            set_ids=[int(set_id) for set_id in payload.get("stickerSets") or []],
            marker=int(payload.get("marker") or 0) or None,
        )

    async def get_section_stickers(
        self: "Client",
        section_id: str,
        limit: int = 100,
        marker: Optional[int] = None,
    ) -> StickerSearch:
        return await self._find_stickers(marker, sectionId=section_id, count=limit)

    async def search_stickers(
        self: "Client",
        query: str,
        limit: int = 30,
        marker: Optional[int] = None,
    ) -> StickerSearch:
        return await self._find_stickers(marker, type="STICKER", query=query, count=limit)

    async def search_sticker_sets(
        self: "Client",
        query: str,
        limit: int = 30,
        marker: Optional[int] = None,
    ) -> StickerSearch:
        return await self._find_stickers(marker, type="STICKER_SET", query=query, count=limit)

    async def add_favorite_sticker(self: "Client", sticker_id: int) -> None:
        await self._request(Opcode.ADD_FAVORITE_STICKER, {"type": "FAVORITE_STICKER", "id": Int64(sticker_id)})

    async def remove_favorite_sticker(self: "Client", sticker_id: int) -> None:
        await self._request(Opcode.REMOVE_FAVORITE_STICKER, {"type": "FAVORITE_STICKER", "ids": [Int64(sticker_id)]})

    async def clear_recent_stickers(self: "Client") -> None:
        await self._request(Opcode.UPDATE_STICKER_SECTION, {"type": "RECENT", "ids": []})

    async def add_sticker_set(self: "Client", set_id: int) -> None:
        await self._request(Opcode.ADD_FAVORITE_STICKER, {"type": "FAVORITE_STICKER_SET", "id": Int64(set_id)})

    async def remove_sticker_set(self: "Client", set_id: int) -> None:
        await self._request(Opcode.REMOVE_FAVORITE_STICKER, {"type": "FAVORITE_STICKER_SET", "ids": [Int64(set_id)]})
