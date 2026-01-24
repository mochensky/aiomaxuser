import html
from typing import Dict, Any, List
from typing import Optional

from ..enums import MessageStatus
from ..models import Message, PhotoAttachment, VideoAttachment, FileAttachment, Attachment, ForwardedMessage, \
    ControlAttachment, Channel


def _utf16_index_to_py_index(text: str, utf16_index: int) -> int:
    if utf16_index <= 0:
        return 0
    b = text.encode('utf-16-le', 'surrogatepass')
    byte_index = utf16_index * 2
    if byte_index >= len(b):
        return len(text)
    prefix = b[:byte_index]
    try:
        prefix_decoded = prefix.decode('utf-16-le', 'surrogatepass')
        return len(prefix_decoded)
    except Exception:
        return min(utf16_index, len(text))


def parse_html_text(text: str, elements: List[Dict[str, Any]]) -> str:
    if not elements:
        return html.escape(text)

    events = []
    for elem in elements:
        typ = elem.get("type")
        start_utf16 = elem.get("from", 0)
        length_utf16 = elem.get("length", 0)
        if length_utf16 <= 0:
            continue

        start = _utf16_index_to_py_index(text, start_utf16)
        end = _utf16_index_to_py_index(text, start_utf16 + length_utf16)

        if typ == "STRONG":
            events.append((start, "open", "<b>"))
            events.append((end, "close", "</b>"))
        elif typ == "EMPHASIZED":
            events.append((start, "open", "<i>"))
            events.append((end, "close", "</i>"))
        elif typ == "UNDERLINE":
            events.append((start, "open", "<u>"))
            events.append((end, "close", "</u>"))
        elif typ == "STRIKETHROUGH":
            events.append((start, "open", "<s>"))
            events.append((end, "close", "</s>"))

    if not events:
        return html.escape(text)

    events.sort(key=lambda e: (e[0], 0 if e[1] == "close" else 1))

    result = []
    pos = 0
    stack = []

    for event_pos, kind, tag in events:
        if event_pos > pos:
            chunk = text[pos:event_pos]
            result.append(html.escape(chunk))
            pos = event_pos

        if kind == "open":
            result.append(tag)
            tag_name = tag[1:-1].split(" ")[0].strip()
            stack.append(tag_name)
        else:
            tag_name = tag[2:-1].strip()
            if stack and stack[-1] == tag_name:
                stack.pop()
                result.append(tag)
            elif tag_name in stack:
                while stack and stack[-1] != tag_name:
                    tn = stack.pop()
                    result.append(f"</{tn}>")
                if stack and stack[-1] == tag_name:
                    stack.pop()
                    result.append(tag)
            else:
                pass

    if pos < len(text):
        result.append(html.escape(text[pos:]))

    while stack:
        result.append(f"</{stack.pop()}>")

    return "".join(result)


def parse_attachment(attach_data: Dict[str, Any]) -> Optional[Attachment]:
    attach_type = attach_data.get("_type")

    if attach_type == "CONTROL":
        return ControlAttachment(
            _type=attach_type,
            event=attach_data.get("event"),
            userIds=attach_data.get("userIds"),
            userId=attach_data.get("userId")
        )
    elif attach_type == "PHOTO":
        return PhotoAttachment(
            _type=attach_type,
            preview_data=attach_data.get("previewData"),
            base_url=attach_data.get("baseUrl"),
            photo_token=attach_data.get("photoToken"),
            photo_id=attach_data.get("photoId"),
            width=attach_data.get("width"),
            height=attach_data.get("height")
        )
    elif attach_type == "VIDEO":
        return VideoAttachment(
            _type=attach_type,
            video_id=attach_data.get("videoId"),
            token=attach_data.get("token"),
            video_type=attach_data.get("videoType"),
            thumbnail=attach_data.get("thumbnail"),
            preview_data=attach_data.get("previewData"),
            duration=attach_data.get("duration"),
            width=attach_data.get("width"),
            height=attach_data.get("height")
        )
    elif attach_type == "FILE":
        return FileAttachment(
            _type=attach_type,
            file_name=attach_data.get("name"),
            file_size=attach_data.get("size"),
            file_id=attach_data.get("fileId"),
            token=attach_data.get("token"),
            mime_type=attach_data.get("mimeType")
        )
    else:
        return None
        # raise ValueError(f"Unknown attachment type: {attach_type}")


def parse_forwarded_message(link_data: Dict[str, Any], chat_id: Optional[int] = None) -> ForwardedMessage:
    message_data = link_data.get("message", {})
    elements = message_data.get("elements", [])
    formatted_html_text = parse_html_text(message_data.get("text", ""), elements)

    status_str = message_data.get("status")
    status = (
        MessageStatus.EDITED if status_str == "EDITED" else
        MessageStatus.REMOVED if status_str == "REMOVED" else
        MessageStatus.NORMAL
    )

    sender_id = message_data.get("sender")
    channel = None

    if message_data.get("type") == "CHANNEL":
        channel = Channel(
            id=link_data.get("chatId"),
            name=link_data.get("chatName", "Канал"),
            link=link_data.get("chatLink"),
            access_type=link_data.get("chatAccessType"),
            icon_url=link_data.get("chatIconUrl"),
        )
        sender_id = None

    return ForwardedMessage(
        id=message_data.get("id"),
        sender_id=sender_id,
        channel=channel,
        text=message_data.get("text", ""),
        formatted_html_text=formatted_html_text,
        time=message_data.get("time"),
        type=message_data.get("type"),
        status=status,
        attaches=[a for a in [parse_attachment(a) for a in message_data.get("attaches", [])] if a],
        link=message_data.get("link"),
        elements=elements,
        cid=message_data.get("cid")
    )


def parse_message(message_data: Dict[str, Any], chat_id: int) -> Message:
    link_data = message_data.get("link")
    forwarded_message = None
    if link_data and link_data.get("type") == "FORWARD":
        forwarded_message = parse_forwarded_message(link_data, chat_id)

    status_str = message_data.get("status")
    status = (
        MessageStatus.EDITED if status_str == "EDITED" else
        MessageStatus.REMOVED if status_str == "REMOVED" else
        MessageStatus.NORMAL
    )

    elements = message_data.get("elements", [])
    formatted_html_text = parse_html_text(message_data.get("text", ""), elements)

    return Message(
        id=message_data.get("id"),
        chat_id=chat_id,
        sender_id=message_data.get("sender"),
        text=message_data.get("text", ""),
        formatted_html_text=formatted_html_text,
        time=message_data.get("time"),
        update_time=message_data.get("updateTime"),
        type=message_data.get("type"),
        status=status,
        attaches=[attach for attach in [parse_attachment(attach) for attach in message_data.get("attaches", [])] if
                  attach],
        link=link_data,
        reaction_info=message_data.get("reactionInfo"),
        elements=elements,
        cid=message_data.get("cid"),
        forwarded_message=forwarded_message
    )
