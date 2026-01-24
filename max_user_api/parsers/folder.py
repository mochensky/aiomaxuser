from typing import Dict, Any, List

from ..models import Folder


def parse_folder(folder_data: Dict[str, Any]) -> Folder:
    return Folder(
        id=folder_data.get("id", ""),
        title=folder_data.get("title", ""),
        include=folder_data.get("include", []),
        filters=folder_data.get("filters", []),
        options=folder_data.get("options", []),
        update_time=folder_data.get("updateTime", 0),
        source_id=folder_data.get("sourceId", 0)
    )


def parse_folders(folders_data: List[Dict]) -> List[Folder]:
    return [parse_folder(folder_data) for folder_data in folders_data]
