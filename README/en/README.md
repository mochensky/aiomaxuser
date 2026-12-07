# aiomaxuser

An asynchronous Python library for the user API of the [MAX](https://max.ru) messenger. It connects to MAX on behalf of your account just like the web.max.ru web client and lets you read and send messages, work with chats, media and real-time events.

> [!NOTE]
> This is an unofficial library, it is not affiliated with the developers of MAX. Use it only with your own account.

## Contents

- **Getting started**
  - [Features](#features)
  - [Installation](#installation)
  - [MAX session credentials](#max-session-credentials)
  - [Quick start](#quick-start)
- **Client**
  - [Configuration](#configuration)
  - [Starting and stopping](#starting-and-stopping)
  - [Events](#events)
- **Working with the API**
  - [Chats](#chats)
  - [Groups and channels](#groups-and-channels)
  - [Users, contacts and profile](#users-contacts-and-profile)
  - [Messages](#messages)
  - [Reactions](#reactions)
  - [Search](#search)
  - [Formatting](#formatting)
  - [Media](#media)
- **Connection**
  - [Ghost mode](#ghost-mode)
  - [Proxy](#proxy)
  - [MAX version and browser](#max-version-and-browser)
  - [Reconnection and errors](#reconnection-and-errors)
  - [Logging](#logging)
- **Reference**
  - [Models](#models)
  - [Examples](#examples)
  - [Upgrading from 0.1.0](#upgrading-from-010)
  - [Project structure](#project-structure)

## Features

- **The new MAX binary protocol** — MessagePack and LZ4, as in the current web client.
- **Browser-like behavior** — headers, the order of requests and the web client version repeat web.max.ru, the MAX version is updated automatically.
- **Messages** — history, sending, replies, forwarding, editing, deletion, pins and views of posts.
- **Reactions and search** — reactions to messages, search in a chat, in all messages and global search.
- **Groups and channels** — creation, title, photo, members, leaving, deletion and clearing history.
- **Contacts and profile** — adding, renaming, blocking, search by phone and editing the profile.
- **Formatting** — bold, italic, underlined, strikethrough, monospace text, quotes and links via HTML in both directions.
- **Media** — uploading photos, videos and files, getting links and downloading attachments.
- **Real-time events** — new, edited and deleted messages, online status.
- **Chats and users** — chat list, profiles, presence, read marks, "typing...".
- **Ghost mode** — the account is not shown as online.
- **SOCKS5 proxy** — for both WebSocket and media.
- **Auto-reconnect** — with growing delay and an event about an expired session.
- **Fully typed** — dataclass models, enums and `py.typed`.

## Installation

Python 3.10 or newer is required.

```bash
pip install aiomaxuser
```

Or from source:

```bash
git clone https://github.com/mochensky/aiomaxuser
cd aiomaxuser
pip install .
```

## MAX session credentials

Two values are needed to connect: a **token** and a **device ID**. Both are stored in the browser's local storage after you log in.

1. Open [web.max.ru](https://web.max.ru) and log in.
2. Press `F12` to open DevTools.
3. Go to the **Application** tab (Chrome/Edge) or **Storage** (Firefox).
4. Open **Local Storage** → `https://web.max.ru`.
5. Find the `token` field inside the `__oneme_auth` key — this is the token.
6. The `__oneme_device_id` key is the device ID.

> [!IMPORTANT]
> The token is tied to the browser session: if you log out of MAX in the browser, the token stops working. It is convenient to log in to MAX in a separate browser profile and simply close the tab. Never share the token — it gives full access to the account.

## Quick start

```python
import asyncio

from aiomaxuser import Client, Config, Message


async def main() -> None:
    config = Config(token="your_token", device_id="your_device_id")

    async with Client(config) as client:
        print(f"Logged in as {client.me.full_name}")

        @client.on_message
        async def handle_message(message: Message) -> None:
            print(f"[{message.chat_id}] {message.sender_id}: {message.text}")

        await client.send_message(0, "Hello from <b>aiomaxuser</b>!", parse_mode="html")
        await client.idle()


asyncio.run(main())
```

The chat with ID `0` is the "Saved messages" of your account, it is handy for test messages.

## Configuration

All settings are passed to `Config`:

| Field | Default | Description |
|---|---|---|
| `token` | — | MAX session token |
| `device_id` | — | MAX session device ID |
| `user_agent` | `UserAgent()` | browser the client introduces itself as, see [MAX version and browser](#max-version-and-browser) |
| `proxy` | `None` | SOCKS5 proxy, see [Proxy](#proxy) |
| `ghost_mode` | `False` | ghost mode, see [Ghost mode](#ghost-mode) |
| `auto_update_version` | `True` | get the current MAX web client version at startup |
| `auto_reconnect` | `True` | reconnect when the connection is lost |
| `reconnect_delay` | `5.0` | first delay before reconnecting, in seconds |
| `max_reconnect_delay` | `60.0` | maximum delay before reconnecting |
| `request_timeout` | `15.0` | how long to wait for a response |
| `ping_interval` | `30.0` | how often to send a ping, as the web client does |
| `ping_timeout` | `90.0` | after how many seconds without data from the server the connection is considered lost |
| `chats_count` | `40` | how many chats to load at login |

## Starting and stopping

```python
client = Client(config)
await client.start()
...
await client.stop()
```

Or with the context manager, which calls `start()` and `stop()` itself:

```python
async with Client(config) as client:
    await client.idle()
```

| Method / property | Description |
|---|---|
| `await start()` | connect and log in |
| `await stop()` | disconnect |
| `await idle()` | wait until the client is stopped |
| `connected` | whether there is a connection now |
| `me` | profile of the account (`Profile`) |
| `chats` | chats loaded at login: `dict[int, Chat]` |

## Events

Handlers are registered with decorators. A handler can be a regular function or a coroutine.

```python
@client.on_message
async def new_message(message: Message) -> None:
    ...

@client.on_message_edit
async def edited(message: Message) -> None:
    ...
```

| Decorator | Arguments | When it is called |
|---|---|---|
| `on_message` | `Message` | a new message |
| `on_message_edit` | `Message` | a message was edited |
| `on_message_delete` | `Message` | a message was deleted |
| `on_presence` | `Presence` | a user came online or went offline |
| `on_connect` | — | the client connected and logged in (including after reconnection) |
| `on_disconnect` | `str` — reason | the connection was lost |
| `on_session_expired` | `SessionExpiredError` | the MAX session is no longer valid, the client is stopped |
| `on_raw` | `Frame` | any event from the server, for things not covered by the library yet |

MAX does not send back messages sent from the same client, while messages from other devices of the account arrive as usual.

## Chats

| Method | Description |
|---|---|
| `await get_chats(chat_ids)` | get chats by ID |
| `await get_chat(chat_id, refresh=False)` | get a chat from the cache or the server |
| `await open_chat(chat_id)` | "open" a chat, as the web client does |
| `await close_chat(chat_id)` | "close" a chat |
| `await read_chat(chat_id)` | mark the chat as read up to the last message |
| `await mark_read(chat_id, message_id, time)` | mark as read up to a specific message |
| `await send_typing(chat_id, action=TypingAction.TEXT)` | show "typing..." or "sending a photo / video / file" |
| `await pin_message(chat_id, message_id, notify=False)` | pin a message |
| `await unpin_message(chat_id)` | unpin a message |
| `await mute_chat(chat_id, duration=None)` | mute notifications for `duration` seconds or forever |
| `await unmute_chat(chat_id)` | unmute notifications |
| `await resolve_link(link)` | find out which chat or user a MAX link leads to |

```python
await client.read_chat(chat_id)
await client.send_typing(chat_id, TypingAction.PHOTO)
```

## Groups and channels

| Method | Description |
|---|---|
| `await create_group(title, user_ids=())` | create a group |
| `await create_channel(title)` | create a channel |
| `await set_chat_title(chat_id, title)` | change the title |
| `await set_chat_photo(chat_id, photo)` | change the photo (path, bytes or file) |
| `await get_members(chat_id, limit=50)` | members with online status: `list[ChatMember]` |
| `await add_members(chat_id, user_ids, show_history=True)` | add members |
| `await remove_members(chat_id, user_ids, delete_messages=False)` | remove members, optionally with their messages |
| `await leave_chat(chat_id)` | leave a chat |
| `await delete_chat(chat_id, for_everyone=False)` | delete a chat for yourself or for everyone |
| `await clear_history(chat_id, for_everyone=False)` | clear the history |

```python
group = await client.create_group("Team", [user_id])
await client.set_chat_photo(group.id, "logo.png")
message = await client.send_message(group.id, "Hello everyone!")
await client.pin_message(group.id, message.id)
```

## Users, contacts and profile

| Method | Description |
|---|---|
| `await get_users(user_ids)` | user profiles |
| `await get_user(user_id)` | profile of one user |
| `await get_presence(user_ids)` | online status: `dict[int, Presence]` |
| `await find_user_by_phone(phone)` | find a user by phone number |
| `await add_contact(user_id)` | add to contacts |
| `await rename_contact(user_id, first_name, last_name="")` | rename a contact |
| `await remove_contact(user_id)` | remove from contacts |
| `await block_user(user_id)` | block a user |
| `await unblock_user(user_id)` | unblock a user |
| `await update_profile(first_name=None, last_name=None, description=None)` | change the name and description of your profile, fields that are not passed stay the same |

```python
user = await client.get_user(user_id)
print(user.full_name, user.link)

@client.on_presence
def presence_changed(presence: Presence) -> None:
    print(presence.user_id, "online" if presence.online else f"last seen {presence.last_seen}")
```

## Messages

| Method | Description |
|---|---|
| `await get_history(chat_id, limit=30, before=None, after=0)` | chat history, from old to new |
| `await get_message(chat_id, message_id)` | one message by ID |
| `await get_messages(chat_id, message_ids)` | several messages by ID |
| `await get_message_views(chat_id, message_ids)` | views and forwards of channel posts: `dict[int, MessageViews]` |
| `await send_message(chat_id, text, ...)` | send a message |
| `await forward_message(chat_id, from_chat_id, message_id)` | forward a message |
| `await edit_message(chat_id, message_id, text, ...)` | edit a message |
| `await delete_messages(chat_id, message_ids, for_everyone=True)` | delete messages |

```python
message = await client.send_message(chat_id, "Hello!")
reply = await client.send_message(chat_id, "This is a reply", reply_to=message.id)
await client.edit_message(chat_id, message.id, "Hello, world!")
await client.delete_messages(chat_id, [message.id, reply.id])
```

Parameters of `send_message`:

| Parameter | Description |
|---|---|
| `text` | message text |
| `parse_mode` | `"html"` to parse HTML markup, see [Formatting](#formatting) |
| `elements` | ready formatting elements instead of `parse_mode` |
| `reply_to` | ID of the message to reply to |
| `attachments` | attachments, see [Media](#media) |
| `notify` | whether to notify other members |

> [!TIP]
> If `attachments` is not passed to `edit_message`, the attachments of the message are kept and only the text changes. A passed list replaces the attachments entirely, and `attachments=[]` removes them.

## Reactions

| Method | Description |
|---|---|
| `await add_reaction(chat_id, message_id, reaction)` | add an emoji reaction, e.g. `"👍"` |
| `await remove_reaction(chat_id, message_id)` | remove your reaction |
| `await get_reactions(chat_id, message_ids)` | reactions to messages: `dict[int, Reactions]` |
| `await get_reaction_users(chat_id, message_id, limit=100)` | who added which reaction |

```python
reactions = await client.add_reaction(chat_id, message.id, "🔥")
print(reactions.counters, reactions.my_reaction)
```

Reactions also come with messages in the `message.reactions` field.

## Search

| Method | Description |
|---|---|
| `await search_messages(chat_id, query, limit=30, marker=None)` | search messages in a chat |
| `await search_all_messages(query, limit=30, marker=None)` | search messages in all chats |
| `await search(query, limit=40)` | global search of public channels, chats and people: `GlobalSearch` |

Message search returns `MessageSearch`: found messages with highlighted words, the total count and a `marker` for the next page.

```python
page = await client.search_messages(chat_id, "meeting")
while True:
    for found in page.results:
        print(found.message.text, found.highlights)
    if not page.has_more:
        break
    page = await client.search_messages(chat_id, "meeting", marker=page.marker)
```

## Formatting

MAX stores formatting separately from the text, as elements with a position and a length. The library converts it to HTML and back.

```python
await client.send_message(chat_id, '<b>Bold</b>, <i>italic</i> and a <a href="https://max.ru">link</a>', parse_mode="html")

print(message.text)
print(message.html)
```

| HTML | In MAX |
|---|---|
| `<b>`, `<strong>` | bold |
| `<i>`, `<em>` | italic |
| `<u>`, `<ins>` | underlined |
| `<s>`, `<strike>`, `<del>` | strikethrough |
| `<code>`, `<pre>` | monospace |
| `<blockquote>` | quote |
| `<a href="...">` | link |
| `<br>` | line break |

The same functions are available separately: `parse_html(html)` returns the text and a list of `Element`, `to_html(text, elements)` builds HTML back.

## Media

A file is uploaded to MAX first, then the attachment is sent in a message. You can pass a path, bytes or an open file.

```python
photo = await client.upload_photo("cat.jpg")
video = await client.upload_video("video.mp4")
document = await client.upload_file("report.pdf")

await client.send_message(chat_id, "Photo and video", attachments=[photo, video])
```

`upload(file)` chooses a photo, a video or a file by the extension.

| Method | Description |
|---|---|
| `await upload(file, name=None)` | upload with automatic type detection |
| `await upload_photo(file, name=None)` | upload a photo |
| `await upload_video(file, name=None)` | upload a video |
| `await upload_file(file, name=None)` | upload a file |
| `await get_attachment_url(chat_id, message_id, attachment)` | download link of an attachment |
| `await get_video_urls(chat_id, message_id, video)` | all qualities of a video |
| `await download_attachment(chat_id, message_id, attachment, destination=None)` | download an attachment into memory or a file |
| `await download(url, destination=None)` | download by link |

```python
for attachment in message.attachments:
    path = await client.download_attachment(message.chat_id, message.id, attachment, f"downloads/{message.id}")
```

Files are uploaded and downloaded as streams, so even large files are not loaded into memory entirely.

## Ghost mode

In ghost mode the account is not shown as online, as if the web.max.ru tab is in the background. All features keep working.

```python
config = Config(token=..., device_id=..., ghost_mode=True)
```

| Method | Description |
|---|---|
| `await set_ghost_mode(enabled)` | enable or disable the mode on the fly |
| `await show_online(duration=60.0)` | in ghost mode, show the account online for `duration` seconds, e.g. after sending a message |

## Proxy

SOCKS5 proxies are supported. The proxy is used for WebSocket, for uploading and downloading media and for getting the MAX version.

```python
config = Config(token=..., device_id=..., proxy="socks5://user:password@proxy.example.com:1080")
```

## MAX version and browser

The client introduces itself to MAX as the web client in Yandex Browser. With `auto_update_version=True` the library gets the current web client version from web.max.ru at every start, and uses the value from `UserAgent` if it fails.

```python
from aiomaxuser import UserAgent

config = Config(
    token=...,
    device_id=...,
    user_agent=UserAgent(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36",
        sec_ch_ua='"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
        device_name="Google Chrome 158.0",
        screen="1440x2560 1.0x",
    ),
)
```

Fields of `UserAgent`: `user_agent`, `sec_ch_ua`, `sec_ch_ua_platform`, `accept_language`, `locale`, `device_locale`, `os_version`, `device_name`, `app_version`, `screen`, `timezone`.

## Reconnection and errors

When the connection is lost, the client reconnects with a delay from `reconnect_delay` up to `max_reconnect_delay`, logs in again and calls `on_connect`. If the session is no longer valid, the client calls `on_session_expired` and stops.

| Exception | When |
|---|---|
| `MaxUserApiError` | base class of all library errors |
| `ServerError` | MAX returned an error, `code` holds its code |
| `SessionExpiredError` | the token is invalid or the session has ended (a subclass of `ServerError`) |
| `RequestTimeoutError` | no response within `request_timeout` |
| `ConnectionClosedError` | a request was sent without a connection or the connection was lost |
| `InvalidResponseError` | the server response has an unexpected format |
| `UploadError` | media could not be uploaded |

```python
from aiomaxuser import ServerError, SessionExpiredError

try:
    await client.start()
except SessionExpiredError:
    print("A new token is needed")
except ServerError as error:
    print(error.code, error.localized_message)
```

## Logging

The library logs via the standard `logging` module to the `aiomaxuser`, `aiomaxuser.transport`, `aiomaxuser.media` and `aiomaxuser.versions` loggers. At the `DEBUG` level the transport logs all WebSocket frames in both directions (the token is hidden).

```python
import logging

logging.basicConfig(level=logging.INFO)
logging.getLogger("aiomaxuser.transport").setLevel(logging.DEBUG)
```

## Models

**`Message`**

| Field | Description |
|---|---|
| `id`, `chat_id`, `sender_id` | IDs of the message, the chat and the sender |
| `text`, `elements`, `html` | text, formatting and text as HTML |
| `attachments` | attachments |
| `time`, `date` | send time in ms and as `datetime` |
| `update_time`, `edit_date` | edit time |
| `status`, `is_edited`, `is_deleted` | message status |
| `reply_to`, `forwarded` | the replied message or the forwarded message |
| `link` | link to another message (`MessageLink`) |
| `reactions` | reactions (`Reactions`) |
| `cid`, `type`, `raw` | service fields and raw data |

**`Chat`** — `id`, `type` (`ChatType.DIALOG`, `CHAT`, `CHANNEL`), `title`, `status`, `owner_id`, `participants`, `participants_count`, `admin_ids`, `icon_url`, `link`, `created`, `modified`, `join_time`, `last_message`, `pinned_message`, `is_dialog`, `companion_id(my_id)`.

**`User`** — `id`, `first_name`, `last_name`, `full_name`, `phone`, `description`, `link`, `photo_url`, `photo_id`, `account_status`, `update_time`, `options`. **`Profile`** — the same for your own account plus `profile_options`.

**`Presence`** — `user_id`, `status`, `online`, `seen`, `last_seen`.

**`Reactions`** — `counters` (reaction → count), `total`, `my_reaction`. **`ReactionUser`** — `user_id`, `reaction`.

**`ChatMember`** — `user`, `presence`, `read_mark`. **`MessageViews`** — `views`, `forwards`. **`ResolvedLink`** — `chat`, `user`.

**`MessageSearch`** — `results` (a list of `FoundMessage` with the `message` and `highlights` fields), `total`, `marker`, `has_more`. **`GlobalSearch`** — `chats`, `users`.

**Attachments** — a common `Attachment` class with the `type` field:

| Class | Fields |
|---|---|
| `PhotoAttachment` | `photo_id`, `token`, `base_url`, `url`, `width`, `height`, `preview_data` |
| `VideoAttachment` | `video_id`, `token`, `duration`, `width`, `height`, `thumbnail`, `preview_data` |
| `FileAttachment` | `file_id`, `name`, `size`, `token` |
| `AudioAttachment` | `audio_id`, `url`, `token`, `duration`, `transcription_status` |
| `StickerAttachment` | `sticker_id`, `url`, `width`, `height` |
| `ControlAttachment` | `event`, `user_id`, `user_ids` — system events of a chat |

Every model has a `raw` field with the raw data from the server.

## Examples

The [`examples`](../../examples) folder contains ready scripts. They take the session credentials from the `MAX_TOKEN` and `MAX_DEVICE_ID` environment variables.

| Example | What it does |
|---|---|
| [`basic_usage.py`](../../examples/basic_usage.py) | logs in, lists chats and prints new messages |
| [`echo_bot.py`](../../examples/echo_bot.py) | replies to messages with their own text, reading the chat and showing "typing..." |
| [`send_media.py`](../../examples/send_media.py) | sends files to "Saved messages" |
| [`export_history.py`](../../examples/export_history.py) | saves the history of a chat to JSON |
| [`search_and_react.py`](../../examples/search_and_react.py) | searches messages in a chat and reacts to them |
| [`create_group.py`](../../examples/create_group.py) | creates a group, pins a welcome message and lists the members |

## Upgrading from 0.1.0

> [!WARNING]
> Version 1.0.0 is written from scratch: MAX moved to a new protocol, and the old `ws-api.oneme.ru` address used by 0.1.0 no longer responds. The API of the library has changed too, so code written for 0.1.0 has to be rewritten.

Main differences:

- the project is renamed: the `max-user-api` repository → `aiomaxuser`, the `max_user_api` import → `aiomaxuser`, installation — `pip install aiomaxuser`;
- `UserAgentConfig` → `UserAgent`, the `debug` field is removed — use `logging`;
- `client.chats` is a `dict[int, Chat]` instead of a list;
- `subscribe_to_chat` → `open_chat`;
- `on_deleted` / `on_edited` → `on_message_delete` / `on_message_edit`;
- exceptions: `MaxAPIError` → `MaxUserApiError`, `InvalidTokenError` → `SessionExpiredError`.

## Project structure

```
├── aiomaxuser/
│   ├── api/
│   │   ├── chats.py       — chats, read marks, pins, notifications and links
│   │   ├── contacts.py    — users, presence, contacts and profile
│   │   ├── groups.py      — groups and channels
│   │   ├── media.py       — uploading and downloading media
│   │   ├── messages.py    — history, sending, editing, deletion
│   │   ├── reactions.py   — reactions
│   │   └── search.py      — search
│   ├── transport/
│   │   ├── connection.py  — WebSocket, requests, pings
│   │   └── protocol.py    — MAX binary protocol (MessagePack, LZ4)
│   ├── types/             — data models
│   ├── client.py          — client, events, reconnection
│   ├── config.py          — settings
│   ├── enums.py           — enums
│   ├── errors.py          — exceptions
│   ├── formatting.py      — HTML formatting
│   └── versions.py        — automatic update of the MAX version
├── examples/              — examples
└── pyproject.toml
```
