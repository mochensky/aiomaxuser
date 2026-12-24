from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any, Iterable, List

from ..enums import FolderFilter, Opcode
from ..types import ALL_CHATS_FOLDER_ID, Folder

if TYPE_CHECKING:
    from ..client import Client


class FoldersMixin:
    async def get_folders(self: "Client") -> List[Folder]:
        payload = await self._request(Opcode.GET_FOLDERS, {"folderSync": 0})
        folders = {folder.id: folder for folder in map(Folder.parse, payload.get("folders") or [])}
        order = [folder_id for folder_id in payload.get("foldersOrder") or [] if folder_id in folders]
        return [folders.pop(folder_id) for folder_id in order] + list(folders.values())

    async def create_folder(
        self: "Client",
        title: str,
        chat_ids: Iterable[int] = (),
        *,
        filters: Iterable[FolderFilter] = (),
        excluded_ids: Iterable[int] = (),
    ) -> Folder:
        folder = Folder(
            id=str(uuid.uuid4()),
            title=title,
            chat_ids=list(chat_ids),
            excluded_ids=list(excluded_ids),
            filters=[int(value) for value in filters],
        )
        return await self.save_folder(folder)

    async def save_folder(self: "Client", folder: Folder) -> Folder:
        payload: Any = await self._request(Opcode.SAVE_FOLDER, folder.to_request())
        return Folder.parse(payload.get("folder"))

    async def reorder_folders(self: "Client", folder_ids: Iterable[str]) -> None:
        order = [folder_id for folder_id in folder_ids if folder_id != ALL_CHATS_FOLDER_ID]
        await self._request(Opcode.REORDER_FOLDERS, {"foldersOrder": [ALL_CHATS_FOLDER_ID, *order]})

    async def delete_folder(self: "Client", folder_id: str) -> None:
        await self._request(Opcode.DELETE_FOLDERS, {"folderIds": [folder_id]})
