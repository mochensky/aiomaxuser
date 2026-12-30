# aiomaxuser

An asynchronous Python library for the user API of the [MAX](https://max.ru) messenger. It connects to MAX on behalf of your account just like the web.max.ru web client and lets you read and send messages, work with chats, media and real-time events.

> [!NOTE]
> This is an unofficial library, it is not affiliated with the developers of MAX. Use it only with your own account.

## Contents

- **Getting started**
  - [Features](#features)
  - [Installation](#installation)
  - [MAX session credentials](#max-session-credentials)
  - [Logging in with the library](#logging-in-with-the-library)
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
  - [Polls](#polls)
  - [Stickers](#stickers)
  - [Folders](#folders)
  - [Stories](#stories)
  - [Bots and calls](#bots-and-calls)
  - [Sessions and password](#sessions-and-password)
  - [Reports](#reports)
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

- **The new MAX binary protocol** - MessagePack and LZ4, as in the current web client.
- **Browser-like behavior** - headers, the order of requests and the web client version repeat web.max.ru, the MAX version is updated automatically.
- **Messages** - history, sending, replies, forwarding, editing, deletion, scheduled messages, comments, pins and views of posts.
- **Reactions and search** - reactions to messages, search in a chat, in all messages and global search.
- **Groups and channels** - creation, settings, members, administrators, join requests, invite links, deletion and clearing history.
- **Contacts and profile** - adding, renaming, blocking, search by phone and editing the profile.
- **Formatting** - bold, italic, underlined, strikethrough, monospace text, quotes and links via HTML in both directions.
- **Media** - uploading photos, videos, files, voice and round video messages, downloading attachments, transcribing voice messages.
- **Polls, stickers, folders, stories and bots** - what the web version has, except for the calls themselves.
- **Logging in** - with a QR code or a phone number, the list of sessions and the password.
- **Real-time events** - messages, reactions, read marks, "typing...", chat changes, online status and others.
- **Chats and users** - the full chat list with unread counters, profiles, presence, drafts.
- **Ghost mode** - the account is not shown as online.
- **SOCKS5 proxy** - for both WebSocket and media.
- **Auto-reconnect** - with growing delay and an event about an expired session.
- **Fully typed** - dataclass models, enums and `py.typed`.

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
5. Find the `token` field inside the `__oneme_auth` key - this is the token.
6. The `__oneme_device_id` key is the device ID.

> [!IMPORTANT]
> The token is tied to the browser session: if you log out of MAX in the browser, the token stops working. It is convenient to log in to MAX in a separate browser profile and simply close the tab. Never share the token - it gives full access to the account.

## Logging in with the library

The token can also be obtained without a browser: the `Auth` class logs in with a QR code that is scanned in the MAX app.

```python
from aiomaxuser import Auth, PasswordRequiredError

async with Auth() as auth:
    qr = await auth.create_qr()
    print(qr.link)
    try:
        credentials = await auth.wait_qr(qr)
    except PasswordRequiredError as error:
        credentials = await auth.check_password(error.challenge, input("Password: "))

config = Config(token=credentials.token, device_id=credentials.device_id)
```

The `qr.link` has to be shown as a QR code, a ready script is [`login.py`](../../examples/login.py). Log in once and save the `Credentials`: every login creates a new session in the account.

| Method | Description |
|---|---|
| `await create_qr()` | create a QR code: `QrCode` with the `link` and `ttl` (lifetime in seconds) fields |
| `await wait_qr(qr)` | wait for confirmation in the app and get `Credentials` |
| `await get_captcha_link(phone)` | link to the "not a robot" check for a phone number, or `None` if it is not needed |
| `await request_code(phone, captcha_token=None, resend=False)` | request a login code by phone number: `SentCode` |
| `await check_code(sent_code, code)` | log in with the code from the SMS |
| `await get_call_number(sent_code)` | number to call if `sent_code.by_call` |
| `await wait_call(sent_code)` | wait for the call and log in |
| `await check_password(challenge, password)` | enter the account password after `PasswordRequiredError` |
| `await register(token, first_name, last_name=None)` | create an account after `RegistrationRequiredError` |

> [!NOTE]
> To log in by phone number, MAX requires passing the "not a robot" check. The library does not bypass it: `get_captcha_link` returns the link, and the token of the passed check goes to `request_code`. That is why logging in with a QR code is easier.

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
| `token` | - | MAX session token |
| `device_id` | - | MAX session device ID |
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
| `chats` | loaded chats, updated by events: `dict[int, Chat]` |
| `users` | known users: `dict[int, User]` |
| `contacts` | contacts: `list[User]` |
| `settings` | account settings: `dict` |
| `dialog_id(user_id)` | ID of the private chat with a user |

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
| `on_messages_delete` | `DeletedMessages` | messages were deleted, their IDs are in `message_ids` |
| `on_reactions` | `ReactionsUpdate` | reactions to a message changed |
| `on_read` | `ReadMark` | you or another member read the chat up to `time` |
| `on_typing` | `Typing` | another member is typing or sending media |
| `on_pinned` | `PinnedState` | pinned messages changed |
| `on_scheduled` | `ScheduledUpdate` | a scheduled message was added, edited, deleted or sent |
| `on_draft` | `Draft` | a draft was changed on another device, an empty `text` means it was deleted |
| `on_transcription` | `Transcription` | a transcription of a voice message is ready |
| `on_chat` | `Chat` | a chat changed: title, members, permissions |
| `on_contact` | `User` | a user or a contact changed |
| `on_profile` | `Profile` | your profile changed |
| `on_settings` | `dict` | account settings changed |
| `on_folders` | `list[Folder]` | folders changed |
| `on_stories` | `StoryOwner` | stories of someone changed |
| `on_call` | `IncomingCall` | an incoming call |
| `on_call_history` | `CallHistoryUpdate` | `calls` were added to the call history or `removed_ids` were removed from it |
| `on_token` | `str` | MAX issued a new token, save it instead of the old one |
| `on_presence` | `Presence` | a user came online or went offline |
| `on_connect` | - | the client connected and logged in (including after reconnection) |
| `on_disconnect` | `str` - reason | the connection was lost |
| `on_session_expired` | `SessionExpiredError` | the MAX session is no longer valid, the client is stopped |
| `on_raw` | `Frame` | any event from the server, for things not covered by the library yet |

MAX reports a deletion with one of two events, `on_message_delete` or `on_messages_delete`, so handle both.

MAX does not send back messages sent from the same client, while messages from other devices of the account arrive as usual.

## Chats

| Method | Description |
|---|---|
| `await get_chats(chat_ids)` | get chats by ID |
| `await get_chat(chat_id, refresh=False)` | get a chat from the cache or the server |
| `await load_all_chats()` | load all chats of the account, not only the first `chats_count` |
| `await open_chat(chat_id, post_id=None)` | "open" a chat, as the web client does |
| `await close_chat(chat_id, post_id=None)` | "close" a chat |
| `await read_chat(chat_id)` | mark the chat as read up to the last message |
| `await mark_read(chat_id, message_id, time)` | mark as read up to a specific message |
| `await mark_unread(chat_id, time)` | mark as unread starting from the message with this `time` |
| `await send_typing(chat_id, action=TypingAction.TEXT)` | show "typing..." or "sending a photo / video / file" |
| `await pin_message(chat_id, message_id, notify=False)` | pin a message |
| `await unpin_message(chat_id)` | unpin a message |
| `await pin_messages(chat_id, message_ids, for_me=False, notify=False)` | pin several messages, for everyone or only for yourself |
| `await unpin_messages(chat_id, message_ids)` | unpin these messages |
| `await unpin_all_messages(chat_id)` | unpin all messages |
| `await hide_pinned_message(chat_id, hidden=True)` | hide the pinned message for yourself, `hidden=False` shows it again |
| `await get_pinned_messages(chat_id, limit=30, before=None)` | pinned messages |
| `await get_pinned_state(chat_id)` | how many messages are pinned: `PinnedState` |
| `await mute_chat(chat_id, duration=None)` | mute notifications for `duration` seconds or forever |
| `await unmute_chat(chat_id)` | unmute notifications |
| `await resolve_link(link)` | find out which chat or user a MAX link leads to |
| `await join_chat(link)` | join a chat or a channel by a link |
| `await get_link_preview(url)` | link preview: `LinkAttachment` or `None` |
| `await get_chat_media(chat_id, types=(PHOTO, VIDEO), limit=50, before_id=None)` | messages with media, the types are `ChatMediaType`: `ChatMedia` |
| `await get_common_chats(user_id, limit=50)` | chats in common with a user |
| `iter_common_chats(user_id)` | iterate over all common chats with `async for` |
| `await get_similar_channels(chat_id)` | similar channels |
| `await save_draft(chat_id, text, reply_to=None)` | save a draft |
| `await delete_draft(chat_id)` | delete a draft |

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
| `await set_chat_description(chat_id, description)` | change the description |
| `await set_chat_options(chat_id, **options)` | change settings, e.g. `COMMENTS=True` or `JOIN_REQUEST=True` |
| `await set_chat_link(chat_id, link)` | make the chat public with this link |
| `await remove_chat_link(chat_id)` | make the chat private |
| `await revoke_private_link(chat_id)` | reset the private link |
| `await transfer_ownership(chat_id, user_id)` | transfer ownership to an administrator |
| `await get_members(chat_id, limit=50, member_type=MemberType.MEMBER, query=None)` | members with online status: `list[ChatMember]` |
| `iter_members(chat_id, member_type=..., query=None)` | iterate over all members with `async for` |
| `await set_admin(chat_id, user_id, permissions=None)` | make a user an administrator with `AdminPermission` rights |
| `await remove_admin(chat_id, user_id)` | remove an administrator |
| `await block_members(chat_id, user_ids)` | block in the chat |
| `await unblock_members(chat_id, user_ids)` | unblock in the chat |
| `await accept_join_requests(chat_id, user_ids, show_history=True)` | accept join requests |
| `await decline_join_requests(chat_id, user_ids)` | decline join requests |
| `await get_invite_links(chat_id)` | additional invite links: `list[InviteLink]` |
| `await create_invite_link(chat_id, title=None)` | create an invite link |
| `await delete_invite_links(chat_id, link_ids)` | delete invite links |
| `await get_chat_reactions(chat_id)` | which reactions are allowed: `ChatReactions` |
| `await set_chat_reactions(chat_id, enabled=True, limit=None, reactions=None, included=True)` | set up reactions, `included=False` forbids the listed ones |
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
| `await add_contact_by_phone(phone, first_name=None, last_name=None)` | add to contacts by phone number |
| `await rename_contact(user_id, first_name, last_name="")` | rename a contact |
| `await remove_contact(user_id)` | remove from contacts |
| `await block_user(user_id)` | block a user |
| `await unblock_user(user_id)` | unblock a user |
| `await get_blocked_users(limit=100, offset=0)` | blocked users |
| `await get_user_photos(user_id, limit=50, offset=0)` | links to profile photos |
| `await get_organizations(organization_ids)` | organizations by the IDs from `organization_ids`: `list[Organization]` |
| `await update_profile(first_name=None, last_name=None, description=None, link=None)` | change the name, description and link of your profile, fields that are not passed stay the same |
| `await set_profile_photo(photo)` | change the profile photo |
| `await delete_profile_photo()` | delete the profile photo |
| `await update_settings(**settings)` | change account settings, e.g. `HIDDEN=True` |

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
| `iter_history(chat_id, before=None, post_id=None)` | iterate over the whole history with `async for`, from new to old |
| `await get_message(chat_id, message_id)` | one message by ID |
| `await get_messages(chat_id, message_ids)` | several messages by ID |
| `await get_message_views(chat_id, message_ids)` | views and forwards of channel posts: `dict[int, MessageViews]` |
| `await get_comment_counts(chat_id, post_ids)` | how many comments channel posts have: `dict[int, int]` |
| `await send_message(chat_id, text, ...)` | send a message |
| `await forward_message(chat_id, from_chat_id, message_id)` | forward a message |
| `await edit_message(chat_id, message_id, text, ...)` | edit a message |
| `await delete_messages(chat_id, message_ids, for_everyone=True)` | delete messages |
| `await get_scheduled_messages(chat_id, limit=100)` | scheduled messages |
| `await delete_scheduled_messages(chat_id, message_ids)` | delete scheduled messages |
| `await delete_comment(chat_id, post_id, message_id, author_id)` | delete someone's comment in your channel |
| `await block_commenter(chat_id, post_id, message_id, author_id, delete_messages=False)` | forbid the author to comment in your channel, optionally deleting their comments |
| `await unblock_commenter(chat_id, author_id)` | let the author comment again |
| `await send_sticker(chat_id, sticker_id)` | send a sticker |
| `await send_contact(chat_id, user_id)` | send a contact |
| `await send_location(chat_id, latitude, longitude)` | send a location |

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
| `silent` | send without sound |
| `send_at` | schedule the message: `datetime` or time in ms |
| `post_id` | ID of a channel post to leave a comment |
| `channel_id` | write the comment on behalf of your channel |

`send_sticker`, `send_contact`, `send_location` and `send_poll` take the same parameters, except for the text and attachments.

To go through the history beyond one page:

```python
async for message in client.iter_history(chat_id):
    print(message.date, message.text)
```

```python
from datetime import datetime, timedelta

await client.send_message(chat_id, "Reminder", send_at=datetime.now() + timedelta(hours=1))

comments = await client.get_history(channel_id, post_id=post.id)
await client.send_message(channel_id, "Great post", post_id=post.id)
```

Comments on channel posts are messages with a `post_id`. The methods for history, sending, editing, deletion, reactions, reports and downloading media have this parameter. The `author_id` of a channel is negative.

> [!TIP]
> If `attachments` is not passed to `edit_message`, the attachments of the message are kept and only the text changes. A passed list replaces the attachments entirely, and `attachments=[]` removes them.

## Reactions

| Method | Description |
|---|---|
| `await add_reaction(chat_id, message_id, reaction)` | add an emoji reaction, e.g. `"👍"` |
| `await remove_reaction(chat_id, message_id)` | remove your reaction |
| `await get_reactions(chat_id, message_ids)` | reactions to messages: `dict[int, Reactions]` |
| `await get_reaction_users(chat_id, message_id, limit=100, reaction=None)` | who added which reaction |
| `iter_reaction_users(chat_id, message_id, reaction=None)` | iterate over everyone who reacted with `async for` |
| `await read_reactions(chat_id, message_id)` | mark reactions to your message as seen |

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
| `<a href="max://user/ID">` | user mention |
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

```python
voice = await client.upload_voice("voice.ogg", duration=4.2)
await client.send_message(chat_id, attachments=[voice])
```

`upload(file)` chooses a photo, a video or a file by the extension.

| Method | Description |
|---|---|
| `await upload(file, name=None)` | upload with automatic type detection |
| `await upload_photo(file, name=None)` | upload a photo |
| `await upload_video(file, name=None)` | upload a video |
| `await upload_file(file, name=None)` | upload a file |
| `await upload_voice(file, duration, name=None, wave=None)` | upload a voice message, `duration` in seconds |
| `await upload_video_message(file, duration, name=None, wave=None)` | upload a round video message |
| `await get_attachment_url(chat_id, message_id, attachment)` | download link of an attachment |
| `await get_video_urls(chat_id, message_id, video)` | all qualities of a video |
| `await get_audio_urls(chat_id, message_id, audio)` | links to a voice message in different formats |
| `await get_photos(chat_id, message_id, photo_ids)` | get photos with refreshed links |
| `await transcribe(chat_id, message_id, media, timeout=60.0)` | transcribe a voice or video message to text |
| `await download_attachment(chat_id, message_id, attachment, destination=None)` | download an attachment into memory or a file |
| `await download(url, destination=None)` | download by link |

```python
for attachment in message.attachments:
    path = await client.download_attachment(message.chat_id, message.id, attachment, f"downloads/{message.id}")
```

Files are uploaded and downloaded as streams, so even large files are not loaded into memory entirely.

## Polls

| Method | Description |
|---|---|
| `await send_poll(chat_id, title, answers, settings=PollSettings.NONE)` | send a poll |
| `await vote(chat_id, message_id, poll, answer_ids)` | vote |
| `await retract_vote(chat_id, message_id, poll)` | retract the vote |
| `await get_poll(chat_id, message_id, poll_id)` | get fresh results |
| `await get_poll_voters(chat_id, message_id, poll_id, answer_id, limit=30)` | who chose an answer |
| `iter_poll_voters(chat_id, message_id, poll_id, answer_id)` | iterate over everyone who chose an answer with `async for` |
| `await close_poll(chat_id, message_id, poll)` | close your poll |

```python
message = await client.send_poll(
    chat_id,
    "When do we meet?",
    ["Today", "Tomorrow"],
    PollSettings.ANONYMOUS | PollSettings.MULTIPLE,
)
poll = message.attachments[0]
poll = await client.vote(chat_id, message.id, poll, [poll.answers[0].id])
print([(answer.text, answer.votes) for answer in poll.answers])
```

## Stickers

| Method | Description |
|---|---|
| `await search_stickers(query, limit=30, marker=None)` | find stickers: `StickerSearch` with their IDs |
| `await search_sticker_sets(query, limit=30, marker=None)` | find sticker sets |
| `await get_stickers(sticker_ids)` | stickers by ID: `list[Sticker]` |
| `await get_sticker_sets(set_ids)` | sets by ID: `list[StickerSet]` |
| `await get_animated_emoji(emoji_ids)` | animated emoji by ID |
| `await get_sticker_sections()` | sections of the sticker panel: `list[StickerSection]` |
| `await get_section_stickers(section_id, limit=100, marker=None)` | next page of a section |
| `await add_favorite_sticker(sticker_id)` | add a sticker to favorites |
| `await remove_favorite_sticker(sticker_id)` | remove a sticker from favorites |
| `await add_sticker_set(set_id)` | add a set to your account |
| `await remove_sticker_set(set_id)` | remove a set from your account |
| `await clear_recent_stickers()` | clear recent stickers |

## Folders

| Method | Description |
|---|---|
| `await get_folders()` | folders in order: `list[Folder]` |
| `await create_folder(title, chat_ids=(), filters=(), excluded_ids=())` | create a folder from chats and `FolderFilter` filters |
| `await save_folder(folder)` | save a changed folder |
| `await reorder_folders(folder_ids)` | change the order |
| `await delete_folder(folder_id)` | delete a folder |

## Stories

| Method | Description |
|---|---|
| `await get_stories_feed(limit=15, cursor=None)` | who has stories: `StoriesFeed` |
| `await get_stories(owner_id, limit=15, marker=0)` | stories of a user, a group or a channel: `list[Story]` |
| `iter_stories(owner_id)` | iterate over all stories with `async for` |
| `await get_stories_by_id(owner_id, story_ids)` | stories by ID |
| `await get_story_owners(owner_ids)` | whether these users and channels have stories: `list[StoryOwner]` |
| `await upload_story_photo(file, name=None)` | upload a photo for a story |
| `await upload_story_video(file, name=None)` | upload a video for a story |
| `await send_story(media, hours=24, contacts_only=False)` | publish a story for 6, 12, 24 or 48 hours |
| `await delete_stories(story_ids)` | delete your stories |
| `await read_story(owner_id, story_id)` | mark as viewed |
| `await react_story(owner_id, story_id, reaction)` | add a reaction, `None` removes it |
| `await get_story_viewers(story_id, reacted_only=False)` | who viewed your story |
| `await hide_stories(user_id)` | hide stories of a user from the feed |
| `await show_stories(user_id)` | return stories of a user to the feed |

## Bots and calls

| Method | Description |
|---|---|
| `await start_bot(bot_id, payload=None)` | start a bot |
| `await stop_bot(bot_id)` | stop a bot |
| `await press_button(chat_id, keyboard, button)` | press a button under a bot message |
| `await get_bot_info(bot_id)` | profile, commands and the start message of a bot: `BotInfo` |
| `await resolve_bot_link(url)` | find out which bot a link leads to: `BotLink` or `None` |
| `await get_bot_commands(bot_id)` | commands of a bot |
| `await get_chat_bot_commands(chat_id)` | commands of the bots in a chat |
| `await get_web_app_url(bot_id, chat_id=None, start_param=None)` | link to the mini app of a bot |
| `await get_calls()` | call history: `list[Call]` |
| `await delete_calls(call_ids=None)` | delete calls from the history, without arguments - all of them |

```python
keyboard = next(item for item in message.attachments if isinstance(item, KeyboardAttachment))
await client.press_button(message.chat_id, keyboard, keyboard.buttons[0][0])
```

The library cannot make or answer calls.

## Sessions and password

| Method | Description |
|---|---|
| `await get_sessions()` | active sessions of the account: `list[Session]` |
| `await terminate_other_sessions()` | terminate all sessions except the current one |
| `await approve_qr(link)` | approve a login on another device by the link from its QR code |
| `await logout()` | log out of the account, the token stops working |
| `await get_two_factor()` | whether the password is enabled, the hint and the email: `TwoFactor` |
| `await set_password(password, hint=None, email=None, get_email_code=None)` | enable the password, `get_email_code` is a coroutine that returns the code from the email |
| `await change_password(password, new_password, hint=None)` | change the password |
| `await remove_password(password)` | disable the password |

## Reports

| Method | Description |
|---|---|
| `await get_report_reasons(target)` | report reasons for a `ReportTarget`: `list[ReportReason]` |
| `await report_messages(chat_id, message_ids, reason_id)` | report messages |
| `await report_chat(chat_id, reason_id)` | report a group or a channel |
| `await report_user(user_id, reason_id)` | report a user or a bot |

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
| `PasswordRequiredError` | a password is needed to log in, `challenge` has the hint |
| `RegistrationRequiredError` | there is no account with this number |
| `LoginExpiredError` | the QR code or the time for the call has expired |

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

The library logs via the standard `logging` module to the `aiomaxuser`, `aiomaxuser.transport`, `aiomaxuser.media` and `aiomaxuser.versions` loggers. At the `DEBUG` level the transport logs all WebSocket frames in both directions (tokens, codes, passwords and phone numbers are hidden).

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
| `views`, `forwards`, `comments_count` | views, forwards and comments of a post |
| `scheduled_time`, `scheduled_date` | when a scheduled message will be sent |
| `post_id` | ID of the post if this is a comment |
| `cid`, `type`, `raw` | service fields and raw data |

**`Chat`** - `id`, `type` (`ChatType.DIALOG`, `CHAT`, `CHANNEL`), `title`, `status`, `owner_id`, `participants`, `participants_count`, `admin_ids`, `icon_url`, `link`, `created`, `modified`, `join_time`, `last_message`, `pinned_message`, `unread_count`, `marked_unread`, `is_unread`, `description`, `access`, `admins`, `options`, `messages_count`, `blocked_count`, `join_requests_count`, `invited_by`, `has_bots`, `pinned_message_hidden`, `organization_ids`, `is_dialog`, `companion_id(my_id)`.

**`User`** - `id`, `first_name`, `last_name`, `full_name`, `phone`, `description`, `link`, `photo_url`, `photo_id`, `account_status`, `update_time`, `options`, `country`, `registration_time`, `web_app`, `organization_ids`, `is_contact`, `is_bot`, `is_blocked`. **`Profile`** - the same for your own account plus `profile_options`, `has_password`.

**`Presence`** - `user_id`, `status`, `online`, `seen`, `last_seen`.

**`Reactions`** - `counters` (reaction → count), `total`, `my_reaction`. **`ReactionUser`** - `user_id`, `reaction`.

**`ChatMember`** - `user`, `presence`, `read_mark`, `chat`, `blocked_by`. **`MessageViews`** - `views`, `forwards`. **`ResolvedLink`** - `chat`, `user`, `message`, `sticker_set`, `start_payload`.

**`MessageSearch`** - `results` (a list of `FoundMessage` with the `message` and `highlights` fields), `total`, `marker`, `has_more`. **`GlobalSearch`** - `chats`, `users`.

**`BotInfo`** - `user`, `commands`, `start_text`, `start_elements`, `start_media`. **`BotLink`** - `bot_id`, `start_param`. **`Organization`** - `id`, `name`, `description`, `icon_url`.

**Attachments** - a common `Attachment` class with the `type` field:

| Class | Fields |
|---|---|
| `PhotoAttachment` | `photo_id`, `token`, `base_url`, `url`, `width`, `height`, `preview_data`, `thumbhash`, `is_gif`, `mp4_url` |
| `VideoAttachment` | `video_id`, `token`, `duration`, `width`, `height`, `thumbnail`, `preview_data`, `thumbhash`, `is_message`, `wave` |
| `FileAttachment` | `file_id`, `name`, `size`, `token`, `preview` |
| `AudioAttachment` | `audio_id`, `url`, `token`, `duration`, `transcription_status`, `wave` |
| `StickerAttachment` | `sticker_id`, `url`, `width`, `height`, `set_id`, `lottie_url`, `video_url`, `tags` |
| `ControlAttachment` | `event`, `user_id`, `user_ids`, `title` - system events of a chat |
| `ContactAttachment` | `contact_id`, `first_name`, `last_name`, `phone`, `photo_url`, `vcard` |
| `LocationAttachment` | `latitude`, `longitude`, `zoom`, `live_period` |
| `LinkAttachment` | `share_id`, `url`, `title`, `description`, `host`, `image` |
| `PollAttachment` | `poll_id`, `title`, `answers`, `settings`, `total`, `voter_ids`, `is_closed` |
| `KeyboardAttachment` | `callback_id`, `buttons` - rows of `Button` with the `type`, `text`, `url`, `payload`, `web_app`, `contact_id` fields |
| `CallAttachment` | `conversation_id`, `call_type`, `hangup_type`, `duration`, `join_link`, `user_ids` |
| `StoryReplyAttachment` | `story_id`, `owner_id`, `preview_url` |

The main models have a `raw` field with the raw data from the server.

## Examples

The [`examples`](../../examples) folder contains ready scripts. They take the session credentials from the `MAX_TOKEN` and `MAX_DEVICE_ID` environment variables.

| Example | What it does |
|---|---|
| [`login.py`](../../examples/login.py) | logging in with a QR code and printing the session credentials, needs the `qrcode` package |
| [`basic_usage.py`](../../examples/basic_usage.py) | logs in, lists chats and prints new messages |
| [`unread_chats.py`](../../examples/unread_chats.py) | prints all unread chats |
| [`echo_bot.py`](../../examples/echo_bot.py) | replies to messages with their own text, reading the chat and showing "typing..." |
| [`send_media.py`](../../examples/send_media.py) | sends files to "Saved messages" |
| [`export_history.py`](../../examples/export_history.py) | saves the history of a chat to JSON |
| [`search_and_react.py`](../../examples/search_and_react.py) | searches messages in a chat and reacts to them |
| [`create_group.py`](../../examples/create_group.py) | creates a group, pins a welcome message and lists the members |

## Upgrading from 0.1.0

> [!WARNING]
> Version 1.0.0 is written from scratch: MAX moved to a new protocol, and the old `ws-api.oneme.ru` address used by 0.1.0 no longer responds. The API of the library has changed too, so code written for 0.1.0 has to be rewritten.

Main differences:

- the project is renamed: the `max-user-api` repository → `aiomaxuser`, the `max_user_api` import → `aiomaxuser`, installation - `pip install aiomaxuser`;
- `UserAgentConfig` → `UserAgent`, the `debug` field is removed - use `logging`;
- `client.chats` is a `dict[int, Chat]` instead of a list;
- `subscribe_to_chat` → `open_chat`;
- `on_deleted` / `on_edited` → `on_message_delete` / `on_message_edit`;
- exceptions: `MaxAPIError` → `MaxUserApiError`, `InvalidTokenError` → `SessionExpiredError`.

## Project structure

```
├── aiomaxuser/
│   ├── api/
│   │   ├── bots.py        - bots and buttons
│   │   ├── calls.py       - call history
│   │   ├── chats.py       - chats, read marks, pins, notifications and links
│   │   ├── contacts.py    - users, presence, contacts and profile
│   │   ├── folders.py     - folders
│   │   ├── groups.py      - groups and channels
│   │   ├── media.py       - uploading and downloading media
│   │   ├── messages.py    - history, sending, editing, deletion
│   │   ├── polls.py       - polls
│   │   ├── reactions.py   - reactions
│   │   ├── reports.py     - reports
│   │   ├── search.py      - search
│   │   ├── sessions.py    - sessions and password
│   │   ├── stickers.py    - stickers
│   │   └── stories.py     - stories
│   ├── transport/
│   │   ├── connection.py  - WebSocket, requests, pings
│   │   └── protocol.py    - MAX binary protocol (MessagePack, LZ4)
│   ├── types/             - data models
│   ├── auth.py            - logging in
│   ├── client.py          - client and reconnection
│   ├── config.py          - settings
│   ├── enums.py           - enums
│   ├── errors.py          - exceptions
│   ├── events.py          - event handling
│   ├── formatting.py      - HTML formatting
│   └── versions.py        - automatic update of the MAX version
├── examples/              - examples
└── pyproject.toml
```
