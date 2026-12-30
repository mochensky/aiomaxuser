from __future__ import annotations

from enum import Enum, IntEnum, IntFlag


class Opcode(IntEnum):
    PING = 1
    INIT = 6
    UPDATE_PROFILE = 16
    AUTH_REQUEST = 17
    AUTH_CONFIRM = 18
    AUTH = 19
    LOGOUT = 20
    UPDATE_SETTINGS = 22
    REGISTER = 23
    FIND_STICKERS = 26
    GET_STICKER_SECTIONS = 27
    GET_STICKERS = 28
    ADD_FAVORITE_STICKER = 29
    GET_CONTACTS = 32
    UPDATE_CONTACT = 34
    GET_PRESENCE = 35
    GET_CONTACTS_BY_STATUS = 36
    GET_CONTACT_PHOTOS = 39
    ADD_CONTACT_BY_PHONE = 41
    REMOVE_PROFILE_PHOTO = 43
    FIND_BY_PHONE = 46
    GET_CHATS = 48
    GET_MESSAGES = 49
    CHAT_MARK = 50
    GET_CHAT_MEDIA = 51
    DELETE_CHAT = 52
    GET_CHATS_LIST = 53
    CLEAR_HISTORY = 54
    UPDATE_CHAT = 55
    JOIN_CHAT = 57
    LEAVE_CHAT = 58
    GET_MEMBERS = 59
    SEARCH = 60
    SEND_MESSAGE = 64
    TYPING = 65
    DELETE_MESSAGE = 66
    EDIT_MESSAGE = 67
    SEARCH_MESSAGES = 68
    GET_LINK_PREVIEW = 70
    GET_MESSAGES_BY_ID = 71
    SEARCH_IN_CHAT = 73
    GET_MESSAGE_STATS = 74
    SUBSCRIBE_CHAT = 75
    UPDATE_MEMBERS = 77
    PHOTO_UPLOAD = 80
    VIDEO_UPLOAD = 82
    GET_VIDEO = 83
    SHOW_PINNED_MESSAGE = 86
    FILE_UPLOAD = 87
    GET_FILE = 88
    RESOLVE_LINK = 89
    GET_COMMENTS_INFO = 91
    DELETE_COMMENT = 94
    GET_SESSIONS = 96
    TERMINATE_SESSIONS = 97
    GET_TWO_FACTOR = 104
    RESOLVE_BOT_LINK = 105
    CHECK_NEW_PASSWORD = 107
    CHECK_PASSWORD_HINT = 108
    REQUEST_EMAIL_CODE = 109
    CHECK_EMAIL_CODE = 110
    UPDATE_TWO_FACTOR = 111
    CREATE_TRACK = 112
    CHECK_PASSWORD = 113
    AUTH_PASSWORD = 115
    PRESS_BUTTON = 118
    SUSPEND_BOT = 119
    ON_MESSAGE = 128
    ON_TYPING = 129
    ON_READ = 130
    ON_CONTACT = 131
    ON_PRESENCE = 132
    ON_SETTINGS = 134
    ON_CHAT = 135
    ON_ATTACH_READY = 136
    ON_CALL = 137
    ON_MESSAGES_DELETE = 142
    GET_BOT_COMMANDS = 144
    GET_BOT_INFO = 145
    ON_DRAFT = 152
    ON_DRAFT_DISCARD = 153
    ON_SCHEDULED_MESSAGE = 154
    ON_REACTIONS = 155
    ON_MY_REACTION = 156
    ON_PROFILE = 159
    GET_WEB_APP = 160
    REPORT = 161
    GET_REPORT_REASONS = 162
    GET_CALLS = 163
    DELETE_CALLS = 164
    ON_CALL_HISTORY = 165
    SAVE_DRAFT = 176
    DISCARD_DRAFT = 177
    ADD_REACTION = 178
    REMOVE_REACTION = 179
    GET_REACTIONS = 180
    GET_REACTION_USERS = 181
    GET_COMMON_CHATS = 198
    TRANSCRIBE = 202
    GET_PHOTOS = 203
    GET_STORIES_FEED = 208
    GET_STORY_OWNERS = 209
    GET_STORY_STATS = 211
    GET_STORY_VIEWERS = 212
    REACT_STORY = 213
    READ_STORY = 214
    SEND_STORY = 215
    ON_STORIES = 216
    DELETE_STORIES = 218
    GET_STORIES = 219
    GET_STORIES_BY_ID = 220
    GET_INVITE_LINKS = 221
    CREATE_INVITE_LINK = 222
    DELETE_INVITE_LINKS = 223
    GET_CAPTCHA = 224
    GET_PINNED_STATE = 240
    GET_PINNED_MESSAGES = 241
    UPDATE_PINNED_MESSAGES = 242
    ON_PINNED = 243
    GET_ORGANIZATIONS = 256
    UPDATE_CHAT_REACTIONS = 257
    GET_CHAT_REACTIONS = 258
    REMOVE_FAVORITE_STICKER = 259
    UPDATE_STICKER_SECTION = 261
    GET_FOLDERS = 272
    SAVE_FOLDER = 274
    REORDER_FOLDERS = 275
    DELETE_FOLDERS = 276
    ON_FOLDERS = 277
    CREATE_QR = 288
    GET_QR_STATUS = 289
    APPROVE_QR = 290
    AUTH_QR = 291
    ON_TRANSCRIPTION = 293
    GET_CALL_STATUS = 294
    GET_SIMILAR_CHANNELS = 300
    GET_AUDIO = 301
    VOTE = 304
    GET_POLL_VOTERS = 305
    GET_POLLS = 306


class ChatType(str, Enum):
    DIALOG = "DIALOG"
    CHAT = "CHAT"
    CHANNEL = "CHANNEL"
    UNKNOWN = "UNKNOWN"

    @classmethod
    def _missing_(cls, value: object) -> "ChatType":
        return cls.UNKNOWN


class MessageStatus(str, Enum):
    NORMAL = "NORMAL"
    EDITED = "EDITED"
    REMOVED = "REMOVED"
    SPAM = "SPAM"
    SCHEDULE_ERROR = "DELAYED_FIRE_ERROR"

    @classmethod
    def _missing_(cls, value: object) -> "MessageStatus":
        return cls.NORMAL


class AttachmentType(str, Enum):
    PHOTO = "PHOTO"
    VIDEO = "VIDEO"
    FILE = "FILE"
    AUDIO = "AUDIO"
    STICKER = "STICKER"
    CONTROL = "CONTROL"
    CONTACT = "CONTACT"
    LOCATION = "LOCATION"
    SHARE = "SHARE"
    POLL = "POLL"
    KEYBOARD = "INLINE_KEYBOARD"
    CALL = "CALL"
    STORY_REPLY = "STORY_REPLY"
    UNKNOWN = "UNKNOWN"

    @classmethod
    def _missing_(cls, value: object) -> "AttachmentType":
        return cls.UNKNOWN


class ElementType(str, Enum):
    STRONG = "STRONG"
    EMPHASIZED = "EMPHASIZED"
    UNDERLINE = "UNDERLINE"
    STRIKETHROUGH = "STRIKETHROUGH"
    MONOSPACED = "MONOSPACED"
    CODE = "CODE"
    QUOTE = "QUOTE"
    HEADING = "HEADING"
    LINK = "LINK"
    USER_MENTION = "USER_MENTION"
    ANIMOJI = "ANIMOJI"
    UNKNOWN = "UNKNOWN"

    @classmethod
    def _missing_(cls, value: object) -> "ElementType":
        return cls.UNKNOWN


class TypingAction(str, Enum):
    TEXT = "TEXT"
    PHOTO = "PHOTO"
    VIDEO = "VIDEO"
    AUDIO = "AUDIO"
    FILE = "FILE"
    STICKER = "STICKER"
    VIDEO_MESSAGE = "VIDEO_MSG"

    @classmethod
    def _missing_(cls, value: object) -> "TypingAction":
        return cls.TEXT


class PresenceStatus(IntEnum):
    OFFLINE = 0
    ONLINE = 1
    RECENTLY = 2
    LONG_AGO = 3

    @classmethod
    def _missing_(cls, value: object) -> "PresenceStatus":
        return cls.OFFLINE


class MemberType(str, Enum):
    MEMBER = "MEMBER"
    ADMIN = "ADMIN"
    BLOCKED = "BLOCKED_MEMBER"
    JOIN_REQUEST = "JOIN_REQUEST"
    COMMENTS_BLOCKED = "COMMENTS_BLACKLIST"


class AdminPermission(IntFlag):
    NONE = 0
    EDIT_AND_DELETE_POSTS = 1
    MANAGE_MEMBERS = 2
    ADD_ADMINS = 4
    CHANGE_INFO = 8
    PIN_MESSAGES = 16
    READ_ALL_MESSAGES = 32
    CALL = 64
    EDIT_LINK = 128
    POST_MESSAGES = 256
    EDIT_MESSAGES = 512
    DELETE_MESSAGES = 1024
    VIEW_STATS = 2048
    GROUP_DEFAULT = 255 & ~ADD_ADMINS
    CHANNEL_DEFAULT = 4095 & ~(EDIT_AND_DELETE_POSTS | ADD_ADMINS | CALL)


class ProfileOption(IntEnum):
    ESIA_VERIFIED = 1
    HAS_PASSWORD = 2
    HAS_EMAIL = 3
    HAS_HINT = 4


class ChatMediaType(str, Enum):
    PHOTO = "PHOTO"
    VIDEO = "VIDEO"
    AUDIO = "AUDIO"
    FILE = "FILE"
    LINK = "SHARE"
    VIDEO_MESSAGE = "VIDEO_MSG"


class PollSettings(IntFlag):
    NONE = 0
    ANONYMOUS = 1
    MULTIPLE = 2
    REVOTE = 4
    CLOSED = 8
    QUIZ = 16
    SUBSCRIBERS_ONLY = 32


class FolderFilter(IntEnum):
    UNREAD = 0
    READ = 1
    CHANNEL = 2
    CHAT = 3
    DIALOG = 4
    OWNER = 5
    ADMIN = 6
    MUTED = 7
    CONTACT = 8
    NOT_CONTACT = 9
    BOT = 10
    NOT_MUTED = 11
    MARKED_UNREAD = 12
    ORGANIZATION = 13
    MENTION = 14


class TranscriptionStatus(IntEnum):
    PROCESSING = 0
    SUCCESS = 1
    FAILED = 2
    MEDIA_NOT_READY = 3

    @classmethod
    def _missing_(cls, value: object) -> "TranscriptionStatus":
        return cls.PROCESSING


class ScheduledAction(IntEnum):
    ADDED = 0
    EDITED = 1
    DELETED = 2
    SENT = 3

    @classmethod
    def _missing_(cls, value: object) -> "ScheduledAction":
        return cls.EDITED


class ReportTarget(IntEnum):
    GROUP = 1
    CHANNEL = 2
    DIALOG_MESSAGE = 3
    GROUP_MESSAGE = 4
    CHANNEL_MESSAGE = 5
    USER = 6
    BOT = 7
    STORY = 9
