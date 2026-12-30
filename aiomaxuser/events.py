from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict

from .enums import MessageStatus, Opcode
from .types import (
    CallHistoryUpdate,
    DeletedMessages,
    Draft,
    Folder,
    IncomingCall,
    Message,
    PinnedState,
    Presence,
    Profile,
    ReactionsUpdate,
    ReadMark,
    ScheduledUpdate,
    StoryOwner,
    Transcription,
    Typing,
    User,
)

if TYPE_CHECKING:
    from .client import Client


class EventsMixin:
    async def _handle_event(self: "Client", opcode: int, payload: Dict[str, Any]) -> None:
        if opcode == Opcode.ON_MESSAGE:
            await self._handle_message(payload)
        elif opcode == Opcode.ON_MESSAGES_DELETE:
            deleted = DeletedMessages.parse(payload)
            if deleted.post_id is None:
                self._store_chat(payload.get("chat"))
            await self._emit("messages_delete", deleted)
        elif opcode == Opcode.ON_READ:
            await self._handle_read(ReadMark.parse(payload))
        elif opcode == Opcode.ON_TYPING:
            await self._emit("typing", Typing.parse(payload))
        elif opcode in (Opcode.ON_REACTIONS, Opcode.ON_MY_REACTION):
            await self._handle_reactions(ReactionsUpdate.parse(payload, opcode == Opcode.ON_MY_REACTION))
        elif opcode == Opcode.ON_CHAT:
            chat = self._store_chat(payload.get("chat"))
            if chat is not None:
                await self._emit("chat", chat)
        elif opcode == Opcode.ON_PINNED:
            await self._emit("pinned", PinnedState.parse(payload.get("pinnedMessagesState")))
        elif opcode == Opcode.ON_SCHEDULED_MESSAGE:
            await self._emit("scheduled", ScheduledUpdate.parse(payload))
        elif opcode in (Opcode.ON_DRAFT, Opcode.ON_DRAFT_DISCARD):
            await self._emit("draft", Draft.parse(payload))
        elif opcode == Opcode.ON_TRANSCRIPTION:
            await self._emit("transcription", Transcription.parse(payload))
        elif opcode == Opcode.ON_CONTACT:
            user = User.parse(payload.get("contact"))
            self.users[user.id] = user
            await self._emit("contact", user)
        elif opcode == Opcode.ON_PROFILE:
            self.me = Profile.parse(payload.get("profile"))
            await self._emit("profile", self.me)
        elif opcode == Opcode.ON_SETTINGS:
            self._update_settings(payload.get("config"))
            await self._emit("settings", self.settings)
        elif opcode == Opcode.ON_FOLDERS:
            await self._emit("folders", [Folder.parse(data) for data in payload.get("folders") or []])
        elif opcode == Opcode.ON_STORIES:
            await self._emit("stories", StoryOwner.parse(payload.get("storiesPreview")))
        elif opcode == Opcode.ON_CALL:
            await self._emit("call", IncomingCall.parse(payload))
        elif opcode == Opcode.ON_CALL_HISTORY:
            await self._emit("call_history", CallHistoryUpdate.parse(payload))
        elif opcode == Opcode.ON_PRESENCE:
            user_id = int(payload.get("userId") or 0)
            await self._emit("presence", Presence.parse(user_id, payload.get("presence")))
        elif opcode == Opcode.ON_ATTACH_READY:
            self._handle_attach_ready(payload)

    async def _handle_message(self: "Client", payload: Dict[str, Any]) -> None:
        data = payload.get("message")
        if not isinstance(data, dict):
            return
        chat_id = int(payload.get("chatId") or 0)
        post_id = payload.get("postId")
        message = Message.parse(data, chat_id, int(post_id) if post_id else None)
        if message.post_id is None:
            self._apply_message(message, payload)
        if message.status == MessageStatus.EDITED:
            await self._emit("message_edit", message)
        elif message.status == MessageStatus.REMOVED:
            await self._emit("message_delete", message)
        else:
            await self._emit("message", message)

    def _apply_message(self: "Client", message: Message, payload: Dict[str, Any]) -> None:
        chat = self._store_chat(payload.get("chat")) or self.chats.get(message.chat_id)
        if chat is None:
            return
        if payload.get("unread") is not None:
            chat.unread_count = int(payload["unread"])
        last = chat.last_message
        if message.status == MessageStatus.REMOVED:
            return
        if last is None or message.id == last.id or message.time > last.time:
            chat.last_message = message

    async def _handle_read(self: "Client", mark: ReadMark) -> None:
        self._apply_read(mark)
        await self._emit("read", mark)

    def _apply_read(self: "Client", mark: ReadMark) -> None:
        chat = self.chats.get(mark.chat_id)
        if chat is None:
            return
        chat.participants[mark.user_id] = mark.time
        if self.me is not None and mark.user_id == self.me.id:
            chat.marked_unread = mark.marked_unread
            if mark.unread_count is not None:
                chat.unread_count = mark.unread_count

    async def _handle_reactions(self: "Client", update: ReactionsUpdate) -> None:
        chat = self.chats.get(update.chat_id)
        last = chat.last_message if chat else None
        if last is not None and last.id == update.message_id and update.post_id is None:
            if not update.is_mine:
                update.reactions.my_reaction = last.reactions.my_reaction
            last.reactions = update.reactions
        await self._emit("reactions", update)
