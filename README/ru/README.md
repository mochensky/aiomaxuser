# aiomaxuser

Асинхронная Python-библиотека для пользовательского API мессенджера [MAX](https://max.ru). Подключается к MAX от имени вашего аккаунта так же, как веб-версия web.max.ru, и позволяет читать и отправлять сообщения, работать с чатами, медиа и событиями в реальном времени.

> [!NOTE]
> Это неофициальная библиотека, она не связана с разработчиками MAX. Используйте её только со своим аккаунтом.

## Содержание

- **Начало работы**
  - [Возможности](#возможности)
  - [Установка](#установка)
  - [Данные сессии MAX](#данные-сессии-max)
  - [Вход через библиотеку](#вход-через-библиотеку)
  - [Быстрый старт](#быстрый-старт)
- **Клиент**
  - [Конфигурация](#конфигурация)
  - [Запуск и остановка](#запуск-и-остановка)
  - [События](#события)
- **Работа с API**
  - [Чаты](#чаты)
  - [Группы и каналы](#группы-и-каналы)
  - [Пользователи, контакты и профиль](#пользователи-контакты-и-профиль)
  - [Сообщения](#сообщения)
  - [Реакции](#реакции)
  - [Поиск](#поиск)
  - [Форматирование](#форматирование)
  - [Медиа](#медиа)
  - [Опросы](#опросы)
  - [Стикеры](#стикеры)
  - [Папки](#папки)
  - [Истории](#истории)
  - [Боты и звонки](#боты-и-звонки)
  - [Сессии и пароль](#сессии-и-пароль)
  - [Жалобы](#жалобы)
- **Подключение**
  - [Режим призрака](#режим-призрака)
  - [Прокси](#прокси)
  - [Версия MAX и браузер](#версия-max-и-браузер)
  - [Переподключение и ошибки](#переподключение-и-ошибки)
  - [Логи](#логи)
- **Справочник**
  - [Модели](#модели)
  - [Примеры](#примеры)
  - [Обновление с версии 0.1.0](#обновление-с-версии-010)
  - [Структура проекта](#структура-проекта)

## Возможности

- **Новый бинарный протокол MAX** - MessagePack и LZ4, как в актуальном веб-клиенте.
- **Поведение как у браузера** - заголовки, порядок запросов и версия веб-клиента повторяют web.max.ru, версия MAX обновляется автоматически.
- **Сообщения** - история, отправка, ответы, пересылка, правка, удаление, отложенные сообщения, комментарии, закрепы и просмотры постов.
- **Реакции и поиск** - реакции на сообщения, поиск по чату, по всем сообщениям и глобальный.
- **Группы и каналы** - создание, настройки, участники, администраторы, заявки, ссылки-приглашения, удаление и очистка истории.
- **Контакты и профиль** - добавление, переименование, блокировка, поиск по номеру и редактирование профиля.
- **Форматирование** - жирный, курсив, подчёркнутый, зачёркнутый, моноширинный текст, цитаты и ссылки через HTML в обе стороны.
- **Медиа** - загрузка фото, видео, файлов, голосовых и кружков, скачивание вложений, расшифровка голосовых.
- **Опросы, стикеры, папки, истории и боты** - всё, что есть в веб-версии, кроме самих звонков.
- **Вход в аккаунт** - по QR-коду или номеру телефона, список сессий и пароль.
- **События в реальном времени** - сообщения, реакции, прочтение, "печатает...", изменения чатов, статусы в сети и другие.
- **Чаты и пользователи** - полный список чатов со счётчиками непрочитанного, профили, статусы, черновики.
- **Режим призрака** - аккаунт не отображается в сети.
- **SOCKS5-прокси** - и для WebSocket, и для загрузки медиа.
- **Автопереподключение** - с нарастающей задержкой и событием об истечении сессии.
- **Полная типизация** - модели на dataclass, перечисления и `py.typed`.

## Установка

Нужен Python 3.10 или новее.

```bash
pip install aiomaxuser
```

Или из исходников:

```bash
git clone https://github.com/mochensky/aiomaxuser
cd aiomaxuser
pip install .
```

## Данные сессии MAX

Для подключения нужны два значения: **токен** и **device ID**. Оба хранятся в локальном хранилище браузера после входа в аккаунт.

1. Откройте [web.max.ru](https://web.max.ru) и войдите в аккаунт.
2. Нажмите `F12`, чтобы открыть DevTools.
3. Перейдите на вкладку **Application** (Chrome/Edge) или **Storage** (Firefox).
4. Откройте **Local Storage** → `https://web.max.ru`.
5. В ключе `__oneme_auth` найдите поле `token` - это токен.
6. Ключ `__oneme_device_id` - это device ID.

> [!IMPORTANT]
> Токен привязан к сессии браузера: если выйти из MAX в браузере, токен перестанет действовать. Удобно войти в MAX в отдельном профиле браузера и просто закрыть вкладку. Никому не передавайте токен - он даёт полный доступ к аккаунту.

## Вход через библиотеку

Токен можно получить и без браузера: класс `Auth` входит в аккаунт по QR-коду, который сканируется в приложении MAX.

```python
from aiomaxuser import Auth, PasswordRequiredError

async with Auth() as auth:
    qr = await auth.create_qr()
    print(qr.link)
    try:
        credentials = await auth.wait_qr(qr)
    except PasswordRequiredError as error:
        credentials = await auth.check_password(error.challenge, input("Пароль: "))

config = Config(token=credentials.token, device_id=credentials.device_id)
```

Ссылку `qr.link` нужно показать как QR-код, готовый скрипт - [`login.py`](../../examples/login.py). Входите один раз и сохраните `Credentials`: каждый вход создаёт новую сессию в аккаунте.

| Метод | Описание |
|---|---|
| `await create_qr()` | создать QR-код: `QrCode` с полями `link` и `ttl` (срок действия в секундах) |
| `await wait_qr(qr)` | дождаться подтверждения в приложении и получить `Credentials` |
| `await get_captcha_link(phone)` | ссылка на проверку "я не робот" для номера или `None`, если она не нужна |
| `await request_code(phone, captcha_token=None, resend=False)` | запросить код для входа по номеру: `SentCode` |
| `await check_code(sent_code, code)` | войти по коду из SMS |
| `await get_call_number(sent_code)` | номер, на который нужно позвонить, если `sent_code.by_call` |
| `await wait_call(sent_code)` | дождаться звонка и войти |
| `await check_password(challenge, password)` | ввести пароль аккаунта после `PasswordRequiredError` |
| `await register(token, first_name, last_name=None)` | создать аккаунт после `RegistrationRequiredError` |

> [!NOTE]
> Для входа по номеру MAX требует пройти проверку "я не робот". Библиотека её не обходит: `get_captcha_link` возвращает ссылку, а токен пройденной проверки передаётся в `request_code`. Поэтому проще входить по QR-коду.

## Быстрый старт

```python
import asyncio

from aiomaxuser import Client, Config, Message


async def main() -> None:
    config = Config(token="ваш_токен", device_id="ваш_device_id")

    async with Client(config) as client:
        print(f"Вы вошли как {client.me.full_name}")

        @client.on_message
        async def handle_message(message: Message) -> None:
            print(f"[{message.chat_id}] {message.sender_id}: {message.text}")

        await client.send_message(0, "Привет из <b>aiomaxuser</b>!", parse_mode="html")
        await client.idle()


asyncio.run(main())
```

Чат с ID `0` - это "Избранное" вашего аккаунта, в него удобно отправлять тестовые сообщения.

## Конфигурация

Все настройки передаются в `Config`:

| Поле | По умолчанию | Описание |
|---|---|---|
| `token` | - | токен сессии MAX |
| `device_id` | - | device ID сессии MAX |
| `user_agent` | `UserAgent()` | браузер, которым представляется клиент, см. [Версия MAX и браузер](#версия-max-и-браузер) |
| `proxy` | `None` | SOCKS5-прокси, см. [Прокси](#прокси) |
| `ghost_mode` | `False` | режим призрака, см. [Режим призрака](#режим-призрака) |
| `auto_update_version` | `True` | получать актуальную версию веб-клиента MAX при запуске |
| `auto_reconnect` | `True` | переподключаться при обрыве связи |
| `reconnect_delay` | `5.0` | первая задержка перед переподключением, в секундах |
| `max_reconnect_delay` | `60.0` | максимальная задержка перед переподключением |
| `request_timeout` | `15.0` | сколько ждать ответа на запрос |
| `ping_interval` | `30.0` | как часто отправлять ping, как веб-клиент |
| `ping_timeout` | `90.0` | через сколько секунд без данных от сервера соединение считается потерянным |
| `chats_count` | `40` | сколько чатов загружать при входе |

## Запуск и остановка

```python
client = Client(config)
await client.start()
...
await client.stop()
```

Или через контекстный менеджер, который сам вызывает `start()` и `stop()`:

```python
async with Client(config) as client:
    await client.idle()
```

| Метод / свойство | Описание |
|---|---|
| `await start()` | подключиться и войти в аккаунт |
| `await stop()` | отключиться |
| `await idle()` | ждать, пока клиент не будет остановлен |
| `connected` | есть ли сейчас соединение |
| `me` | профиль аккаунта (`Profile`) |
| `chats` | загруженные чаты, обновляются событиями: `dict[int, Chat]` |
| `users` | известные пользователи: `dict[int, User]` |
| `contacts` | контакты: `list[User]` |
| `settings` | настройки аккаунта: `dict` |
| `dialog_id(user_id)` | ID личного чата с пользователем |

## События

Обработчики регистрируются декораторами. Обработчик может быть обычной функцией или корутиной.

```python
@client.on_message
async def new_message(message: Message) -> None:
    ...

@client.on_message_edit
async def edited(message: Message) -> None:
    ...
```

| Декоратор | Аргументы | Когда вызывается |
|---|---|---|
| `on_message` | `Message` | новое сообщение |
| `on_message_edit` | `Message` | сообщение отредактировано |
| `on_message_delete` | `Message` | сообщение удалено |
| `on_messages_delete` | `DeletedMessages` | сообщения удалены, в `message_ids` их ID |
| `on_reactions` | `ReactionsUpdate` | изменились реакции на сообщение |
| `on_read` | `ReadMark` | вы или собеседник прочитали чат до времени `time` |
| `on_typing` | `Typing` | собеседник печатает или отправляет медиа |
| `on_pinned` | `PinnedState` | изменились закреплённые сообщения |
| `on_scheduled` | `ScheduledUpdate` | отложенное сообщение добавлено, изменено, удалено или отправлено |
| `on_draft` | `Draft` | черновик изменён на другом устройстве, пустой `text` - черновик удалён |
| `on_transcription` | `Transcription` | готова расшифровка голосового |
| `on_chat` | `Chat` | изменился чат: название, участники, права |
| `on_contact` | `User` | изменился пользователь или контакт |
| `on_profile` | `Profile` | изменился ваш профиль |
| `on_settings` | `dict` | изменились настройки аккаунта |
| `on_folders` | `list[Folder]` | изменились папки |
| `on_stories` | `StoryOwner` | у кого-то изменились истории |
| `on_call` | `IncomingCall` | входящий звонок |
| `on_call_history` | `CallHistoryUpdate` | в истории звонков появились `calls` или исчезли `removed_ids` |
| `on_token` | `str` | MAX выдал новый токен, сохраните его вместо старого |
| `on_presence` | `Presence` | пользователь появился в сети или вышел из неё |
| `on_connect` | - | клиент подключился и вошёл в аккаунт (в том числе после переподключения) |
| `on_disconnect` | `str` - причина | соединение потеряно |
| `on_session_expired` | `SessionExpiredError` | сессия MAX больше не действует, клиент остановлен |
| `on_raw` | `Frame` | любое событие от сервера, для того, чего ещё нет в библиотеке |

Об удалении MAX сообщает одним из двух событий: `on_message_delete` или `on_messages_delete`, поэтому следить нужно за обоими.

Сообщения, отправленные из этого же клиента, MAX обратно не присылает, а сообщения с других устройств аккаунта приходят как обычные.

## Чаты

| Метод | Описание |
|---|---|
| `await get_chats(chat_ids)` | получить чаты по ID |
| `await get_chat(chat_id, refresh=False)` | получить чат из кэша или с сервера |
| `await load_all_chats()` | загрузить все чаты аккаунта, а не только первые `chats_count` |
| `await open_chat(chat_id, post_id=None)` | "открыть" чат, как это делает веб-клиент |
| `await close_chat(chat_id, post_id=None)` | "закрыть" чат |
| `await read_chat(chat_id)` | отметить чат прочитанным до последнего сообщения |
| `await mark_read(chat_id, message_id, time)` | отметить прочитанным до конкретного сообщения |
| `await mark_unread(chat_id, time)` | отметить непрочитанным с сообщения со временем `time` |
| `await send_typing(chat_id, action=TypingAction.TEXT)` | показать "печатает..." или "отправляет фото / видео / файл" |
| `await pin_message(chat_id, message_id, notify=False)` | закрепить сообщение |
| `await unpin_message(chat_id)` | открепить сообщение |
| `await pin_messages(chat_id, message_ids, for_me=False, notify=False)` | закрепить несколько сообщений, у всех или только у себя |
| `await unpin_messages(chat_id, message_ids)` | открепить эти сообщения |
| `await unpin_all_messages(chat_id)` | открепить все сообщения |
| `await hide_pinned_message(chat_id, hidden=True)` | скрыть закреплённое сообщение у себя, `hidden=False` возвращает его |
| `await get_pinned_messages(chat_id, limit=30, before=None)` | закреплённые сообщения |
| `await get_pinned_state(chat_id)` | сколько сообщений закреплено: `PinnedState` |
| `await mute_chat(chat_id, duration=None)` | отключить уведомления на `duration` секунд или навсегда |
| `await unmute_chat(chat_id)` | включить уведомления |
| `await resolve_link(link)` | узнать, на какой чат или пользователя ведёт ссылка MAX |
| `await join_chat(link)` | вступить в чат или канал по ссылке |
| `await get_link_preview(url)` | превью ссылки: `LinkAttachment` или `None` |
| `await get_chat_media(chat_id, types=(PHOTO, VIDEO), limit=50, before_id=None)` | сообщения с медиа, типы - `ChatMediaType`: `ChatMedia` |
| `await get_common_chats(user_id, limit=50)` | общие чаты с пользователем |
| `iter_common_chats(user_id)` | перебрать все общие чаты через `async for` |
| `await get_similar_channels(chat_id)` | похожие каналы |
| `await save_draft(chat_id, text, reply_to=None)` | сохранить черновик |
| `await delete_draft(chat_id)` | удалить черновик |

```python
await client.read_chat(chat_id)
await client.send_typing(chat_id, TypingAction.PHOTO)
```

## Группы и каналы

| Метод | Описание |
|---|---|
| `await create_group(title, user_ids=())` | создать группу |
| `await create_channel(title)` | создать канал |
| `await set_chat_title(chat_id, title)` | изменить название |
| `await set_chat_photo(chat_id, photo)` | изменить аватар (путь, байты или файл) |
| `await set_chat_description(chat_id, description)` | изменить описание |
| `await set_chat_options(chat_id, **options)` | изменить настройки, например `COMMENTS=True` или `JOIN_REQUEST=True` |
| `await set_chat_link(chat_id, link)` | сделать чат публичным с этой ссылкой |
| `await remove_chat_link(chat_id)` | сделать чат приватным |
| `await revoke_private_link(chat_id)` | сбросить приватную ссылку |
| `await transfer_ownership(chat_id, user_id)` | передать права владельца администратору |
| `await get_members(chat_id, limit=50, member_type=MemberType.MEMBER, query=None)` | участники со статусами в сети: `list[ChatMember]` |
| `iter_members(chat_id, member_type=..., query=None)` | перебрать всех участников через `async for` |
| `await set_admin(chat_id, user_id, permissions=None)` | назначить администратора с правами `AdminPermission` |
| `await remove_admin(chat_id, user_id)` | снять администратора |
| `await block_members(chat_id, user_ids)` | заблокировать в чате |
| `await unblock_members(chat_id, user_ids)` | разблокировать в чате |
| `await accept_join_requests(chat_id, user_ids, show_history=True)` | принять заявки на вступление |
| `await decline_join_requests(chat_id, user_ids)` | отклонить заявки |
| `await get_invite_links(chat_id)` | дополнительные ссылки-приглашения: `list[InviteLink]` |
| `await create_invite_link(chat_id, title=None)` | создать ссылку-приглашение |
| `await delete_invite_links(chat_id, link_ids)` | удалить ссылки-приглашения |
| `await get_chat_reactions(chat_id)` | какие реакции разрешены: `ChatReactions` |
| `await set_chat_reactions(chat_id, enabled=True, limit=None, reactions=None, included=True)` | настроить реакции, `included=False` запрещает перечисленные |
| `await add_members(chat_id, user_ids, show_history=True)` | добавить участников |
| `await remove_members(chat_id, user_ids, delete_messages=False)` | удалить участников, при желании вместе с их сообщениями |
| `await leave_chat(chat_id)` | выйти из чата |
| `await delete_chat(chat_id, for_everyone=False)` | удалить чат у себя или у всех |
| `await clear_history(chat_id, for_everyone=False)` | очистить историю |

```python
group = await client.create_group("Команда", [user_id])
await client.set_chat_photo(group.id, "logo.png")
message = await client.send_message(group.id, "Всем привет!")
await client.pin_message(group.id, message.id)
```

## Пользователи, контакты и профиль

| Метод | Описание |
|---|---|
| `await get_users(user_ids)` | профили пользователей |
| `await get_user(user_id)` | профиль одного пользователя |
| `await get_presence(user_ids)` | статусы в сети: `dict[int, Presence]` |
| `await find_user_by_phone(phone)` | найти пользователя по номеру телефона |
| `await add_contact(user_id)` | добавить в контакты |
| `await add_contact_by_phone(phone, first_name=None, last_name=None)` | добавить в контакты по номеру телефона |
| `await rename_contact(user_id, first_name, last_name="")` | переименовать контакт |
| `await remove_contact(user_id)` | удалить из контактов |
| `await block_user(user_id)` | заблокировать пользователя |
| `await unblock_user(user_id)` | разблокировать пользователя |
| `await get_blocked_users(limit=100, offset=0)` | заблокированные пользователи |
| `await get_user_photos(user_id, limit=50, offset=0)` | ссылки на фото профиля |
| `await get_organizations(organization_ids)` | организации по ID из `organization_ids`: `list[Organization]` |
| `await update_profile(first_name=None, last_name=None, description=None, link=None)` | изменить имя, описание и ссылку своего профиля, не переданные поля не меняются |
| `await set_profile_photo(photo)` | изменить аватар |
| `await delete_profile_photo()` | удалить аватар |
| `await update_settings(**settings)` | изменить настройки аккаунта, например `HIDDEN=True` |

```python
user = await client.get_user(user_id)
print(user.full_name, user.link)

@client.on_presence
def presence_changed(presence: Presence) -> None:
    print(presence.user_id, "в сети" if presence.online else f"был(а) {presence.last_seen}")
```

## Сообщения

| Метод | Описание |
|---|---|
| `await get_history(chat_id, limit=30, before=None, after=0)` | история чата, от старых к новым |
| `iter_history(chat_id, before=None, post_id=None)` | перебрать всю историю через `async for`, от новых к старым |
| `await get_message(chat_id, message_id)` | одно сообщение по ID |
| `await get_messages(chat_id, message_ids)` | несколько сообщений по ID |
| `await get_message_views(chat_id, message_ids)` | просмотры и пересылки постов канала: `dict[int, MessageViews]` |
| `await get_comment_counts(chat_id, post_ids)` | сколько комментариев у постов канала: `dict[int, int]` |
| `await send_message(chat_id, text, ...)` | отправить сообщение |
| `await forward_message(chat_id, from_chat_id, message_id)` | переслать сообщение |
| `await edit_message(chat_id, message_id, text, ...)` | отредактировать сообщение |
| `await delete_messages(chat_id, message_ids, for_everyone=True)` | удалить сообщения |
| `await get_scheduled_messages(chat_id, limit=100)` | отложенные сообщения |
| `await delete_scheduled_messages(chat_id, message_ids)` | удалить отложенные сообщения |
| `await delete_comment(chat_id, post_id, message_id, author_id)` | удалить чужой комментарий в своём канале |
| `await block_commenter(chat_id, post_id, message_id, author_id, delete_messages=False)` | запретить автору комментировать в своём канале, при желании удалив его комментарии |
| `await unblock_commenter(chat_id, author_id)` | снова разрешить автору комментировать |
| `await send_sticker(chat_id, sticker_id)` | отправить стикер |
| `await send_contact(chat_id, user_id)` | отправить контакт |
| `await send_location(chat_id, latitude, longitude)` | отправить геопозицию |

```python
message = await client.send_message(chat_id, "Привет!")
reply = await client.send_message(chat_id, "Это ответ", reply_to=message.id)
await client.edit_message(chat_id, message.id, "Привет, мир!")
await client.delete_messages(chat_id, [message.id, reply.id])
```

Параметры `send_message`:

| Параметр | Описание |
|---|---|
| `text` | текст сообщения |
| `parse_mode` | `"html"`, чтобы разобрать HTML-разметку, см. [Форматирование](#форматирование) |
| `elements` | готовые элементы форматирования вместо `parse_mode` |
| `reply_to` | ID сообщения, на которое отвечаем |
| `attachments` | вложения, см. [Медиа](#медиа) |
| `notify` | отправлять ли уведомление собеседникам |
| `silent` | отправить без звука |
| `send_at` | отложить отправку: `datetime` или время в мс |
| `post_id` | ID поста канала, чтобы оставить комментарий |
| `channel_id` | написать комментарий от имени своего канала |

`send_sticker`, `send_contact`, `send_location` и `send_poll` принимают те же параметры, кроме текста и вложений.

Чтобы перебрать историю дальше одной страницы:

```python
async for message in client.iter_history(chat_id):
    print(message.date, message.text)
```

```python
from datetime import datetime, timedelta

await client.send_message(chat_id, "Напоминание", send_at=datetime.now() + timedelta(hours=1))

comments = await client.get_history(channel_id, post_id=post.id)
await client.send_message(channel_id, "Отличный пост", post_id=post.id)
```

Комментарии к постам канала - это сообщения с `post_id`. Этот параметр есть у методов истории, отправки, правки, удаления, реакций, жалоб и скачивания медиа. У авторов-каналов `author_id` отрицательный.

> [!TIP]
> Если не передавать `attachments` в `edit_message`, вложения сообщения сохраняются и меняется только текст. Переданный список заменяет вложения целиком, а `attachments=[]` удаляет их.

## Реакции

| Метод | Описание |
|---|---|
| `await add_reaction(chat_id, message_id, reaction)` | поставить реакцию-эмодзи, например `"👍"` |
| `await remove_reaction(chat_id, message_id)` | убрать свою реакцию |
| `await get_reactions(chat_id, message_ids)` | реакции на сообщения: `dict[int, Reactions]` |
| `await get_reaction_users(chat_id, message_id, limit=100, reaction=None)` | кто и какую реакцию поставил |
| `iter_reaction_users(chat_id, message_id, reaction=None)` | перебрать всех, кто поставил реакцию, через `async for` |
| `await read_reactions(chat_id, message_id)` | отметить реакции на своё сообщение просмотренными |

```python
reactions = await client.add_reaction(chat_id, message.id, "🔥")
print(reactions.counters, reactions.my_reaction)
```

Реакции также приходят вместе с сообщениями в поле `message.reactions`.

## Поиск

| Метод | Описание |
|---|---|
| `await search_messages(chat_id, query, limit=30, marker=None)` | поиск сообщений в чате |
| `await search_all_messages(query, limit=30, marker=None)` | поиск по сообщениям всех чатов |
| `await search(query, limit=40)` | глобальный поиск публичных каналов, чатов и людей: `GlobalSearch` |

Поиск по сообщениям возвращает `MessageSearch`: найденные сообщения с подсвеченными словами, общее число и `marker` для следующей страницы.

```python
page = await client.search_messages(chat_id, "встреча")
while True:
    for found in page.results:
        print(found.message.text, found.highlights)
    if not page.has_more:
        break
    page = await client.search_messages(chat_id, "встреча", marker=page.marker)
```

## Форматирование

MAX хранит форматирование отдельно от текста, в виде элементов с позицией и длиной. Библиотека переводит его в HTML и обратно.

```python
await client.send_message(chat_id, '<b>Жирный</b>, <i>курсив</i> и <a href="https://max.ru">ссылка</a>', parse_mode="html")

print(message.text)
print(message.html)
```

| HTML | В MAX |
|---|---|
| `<b>`, `<strong>` | жирный |
| `<i>`, `<em>` | курсив |
| `<u>`, `<ins>` | подчёркнутый |
| `<s>`, `<strike>`, `<del>` | зачёркнутый |
| `<code>`, `<pre>` | моноширинный |
| `<blockquote>` | цитата |
| `<a href="...">` | ссылка |
| `<a href="max://user/ID">` | упоминание пользователя |
| `<br>` | перенос строки |

Те же функции доступны отдельно: `parse_html(html)` возвращает текст и список `Element`, `to_html(text, elements)` собирает HTML обратно.

## Медиа

Сначала файл загружается в MAX, затем полученное вложение отправляется в сообщении. Можно передать путь, байты или открытый файл.

```python
photo = await client.upload_photo("cat.jpg")
video = await client.upload_video("video.mp4")
document = await client.upload_file("report.pdf")

await client.send_message(chat_id, "Фото и видео", attachments=[photo, video])
```

```python
voice = await client.upload_voice("voice.ogg", duration=4.2)
await client.send_message(chat_id, attachments=[voice])
```

`upload(file)` сам выбирает фото, видео или файл по расширению.

| Метод | Описание |
|---|---|
| `await upload(file, name=None)` | загрузить с автоопределением типа |
| `await upload_photo(file, name=None)` | загрузить фото |
| `await upload_video(file, name=None)` | загрузить видео |
| `await upload_file(file, name=None)` | загрузить файл |
| `await upload_voice(file, duration, name=None, wave=None)` | загрузить голосовое, `duration` в секундах |
| `await upload_video_message(file, duration, name=None, wave=None)` | загрузить видеосообщение (кружок) |
| `await get_attachment_url(chat_id, message_id, attachment)` | ссылка на скачивание вложения |
| `await get_video_urls(chat_id, message_id, video)` | все качества видео |
| `await get_audio_urls(chat_id, message_id, audio)` | ссылки на голосовое в разных форматах |
| `await get_photos(chat_id, message_id, photo_ids)` | получить фото с обновлёнными ссылками |
| `await transcribe(chat_id, message_id, media, timeout=60.0)` | расшифровать голосовое или видеосообщение в текст |
| `await download_attachment(chat_id, message_id, attachment, destination=None)` | скачать вложение в память или в файл |
| `await download(url, destination=None)` | скачать по ссылке |

```python
for attachment in message.attachments:
    path = await client.download_attachment(message.chat_id, message.id, attachment, f"downloads/{message.id}")
```

Файлы загружаются и скачиваются потоково, поэтому даже большие файлы не загружаются в память целиком.

## Опросы

| Метод | Описание |
|---|---|
| `await send_poll(chat_id, title, answers, settings=PollSettings.NONE)` | отправить опрос |
| `await vote(chat_id, message_id, poll, answer_ids)` | проголосовать |
| `await retract_vote(chat_id, message_id, poll)` | отозвать голос |
| `await get_poll(chat_id, message_id, poll_id)` | получить свежие результаты |
| `await get_poll_voters(chat_id, message_id, poll_id, answer_id, limit=30)` | кто выбрал вариант |
| `iter_poll_voters(chat_id, message_id, poll_id, answer_id)` | перебрать всех, кто выбрал вариант, через `async for` |
| `await close_poll(chat_id, message_id, poll)` | завершить свой опрос |

```python
message = await client.send_poll(
    chat_id,
    "Когда встречаемся?",
    ["Сегодня", "Завтра"],
    PollSettings.ANONYMOUS | PollSettings.MULTIPLE,
)
poll = message.attachments[0]
poll = await client.vote(chat_id, message.id, poll, [poll.answers[0].id])
print([(answer.text, answer.votes) for answer in poll.answers])
```

## Стикеры

| Метод | Описание |
|---|---|
| `await search_stickers(query, limit=30, marker=None)` | найти стикеры: `StickerSearch` с их ID |
| `await search_sticker_sets(query, limit=30, marker=None)` | найти наборы |
| `await get_stickers(sticker_ids)` | стикеры по ID: `list[Sticker]` |
| `await get_sticker_sets(set_ids)` | наборы по ID: `list[StickerSet]` |
| `await get_animated_emoji(emoji_ids)` | анимированные эмодзи по ID |
| `await get_sticker_sections()` | разделы панели стикеров: `list[StickerSection]` |
| `await get_section_stickers(section_id, limit=100, marker=None)` | следующая страница раздела |
| `await add_favorite_sticker(sticker_id)` | добавить стикер в избранное |
| `await remove_favorite_sticker(sticker_id)` | убрать стикер из избранного |
| `await add_sticker_set(set_id)` | добавить набор себе |
| `await remove_sticker_set(set_id)` | удалить набор у себя |
| `await clear_recent_stickers()` | очистить недавние стикеры |

## Папки

| Метод | Описание |
|---|---|
| `await get_folders()` | папки по порядку: `list[Folder]` |
| `await create_folder(title, chat_ids=(), filters=(), excluded_ids=())` | создать папку из чатов и фильтров `FolderFilter` |
| `await save_folder(folder)` | сохранить изменённую папку |
| `await reorder_folders(folder_ids)` | изменить порядок |
| `await delete_folder(folder_id)` | удалить папку |

## Истории

| Метод | Описание |
|---|---|
| `await get_stories_feed(limit=15, cursor=None)` | у кого есть истории: `StoriesFeed` |
| `await get_stories(owner_id, limit=15, marker=0)` | истории пользователя, группы или канала: `list[Story]` |
| `iter_stories(owner_id)` | перебрать все истории через `async for` |
| `await get_stories_by_id(owner_id, story_ids)` | истории по ID |
| `await get_story_owners(owner_ids)` | есть ли истории у этих пользователей и каналов: `list[StoryOwner]` |
| `await upload_story_photo(file, name=None)` | загрузить фото для истории |
| `await upload_story_video(file, name=None)` | загрузить видео для истории |
| `await send_story(media, hours=24, contacts_only=False)` | опубликовать историю на 6, 12, 24 или 48 часов |
| `await delete_stories(story_ids)` | удалить свои истории |
| `await read_story(owner_id, story_id)` | отметить просмотренной |
| `await react_story(owner_id, story_id, reaction)` | поставить реакцию, `None` убирает её |
| `await get_story_viewers(story_id, reacted_only=False)` | кто посмотрел вашу историю |
| `await hide_stories(user_id)` | скрыть истории пользователя из ленты |
| `await show_stories(user_id)` | вернуть истории пользователя в ленту |

## Боты и звонки

| Метод | Описание |
|---|---|
| `await start_bot(bot_id, payload=None)` | запустить бота |
| `await stop_bot(bot_id)` | остановить бота |
| `await press_button(chat_id, keyboard, button)` | нажать кнопку под сообщением бота |
| `await get_bot_info(bot_id)` | профиль, команды и приветствие бота: `BotInfo` |
| `await resolve_bot_link(url)` | узнать, на какого бота ведёт ссылка: `BotLink` или `None` |
| `await get_bot_commands(bot_id)` | команды бота |
| `await get_chat_bot_commands(chat_id)` | команды ботов в чате |
| `await get_web_app_url(bot_id, chat_id=None, start_param=None)` | ссылка на мини-приложение бота |
| `await get_calls()` | история звонков: `list[Call]` |
| `await delete_calls(call_ids=None)` | удалить звонки из истории, без аргументов - все |

```python
keyboard = next(item for item in message.attachments if isinstance(item, KeyboardAttachment))
await client.press_button(message.chat_id, keyboard, keyboard.buttons[0][0])
```

Звонить и отвечать на звонки библиотека не умеет.

## Сессии и пароль

| Метод | Описание |
|---|---|
| `await get_sessions()` | активные сессии аккаунта: `list[Session]` |
| `await terminate_other_sessions()` | завершить все сессии, кроме текущей |
| `await approve_qr(link)` | подтвердить вход на другом устройстве по ссылке из его QR-кода |
| `await logout()` | выйти из аккаунта, токен перестанет действовать |
| `await get_two_factor()` | включён ли пароль, подсказка и почта: `TwoFactor` |
| `await set_password(password, hint=None, email=None, get_email_code=None)` | включить пароль, `get_email_code` - корутина, которая вернёт код из письма |
| `await change_password(password, new_password, hint=None)` | сменить пароль |
| `await remove_password(password)` | отключить пароль |

## Жалобы

| Метод | Описание |
|---|---|
| `await get_report_reasons(target)` | причины жалоб для `ReportTarget`: `list[ReportReason]` |
| `await report_messages(chat_id, message_ids, reason_id)` | пожаловаться на сообщения |
| `await report_chat(chat_id, reason_id)` | пожаловаться на группу или канал |
| `await report_user(user_id, reason_id)` | пожаловаться на пользователя или бота |

## Режим призрака

В режиме призрака аккаунт не отображается в сети, как будто вкладка web.max.ru свёрнута. Все функции при этом работают.

```python
config = Config(token=..., device_id=..., ghost_mode=True)
```

| Метод | Описание |
|---|---|
| `await set_ghost_mode(enabled)` | включить или выключить режим на лету |
| `await show_online(duration=60.0)` | в режиме призрака показать аккаунт в сети на `duration` секунд, например после отправки сообщения |

## Прокси

Поддерживаются SOCKS5-прокси. Прокси используется и для WebSocket, и для загрузки и скачивания медиа, и для получения версии MAX.

```python
config = Config(token=..., device_id=..., proxy="socks5://user:password@proxy.example.com:1080")
```

## Версия MAX и браузер

Клиент представляется MAX как веб-клиент в Яндекс Браузере. При `auto_update_version=True` при каждом запуске библиотека получает актуальную версию веб-клиента с web.max.ru, а если не получилось - использует значение из `UserAgent`.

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

Поля `UserAgent`: `user_agent`, `sec_ch_ua`, `sec_ch_ua_platform`, `accept_language`, `locale`, `device_locale`, `os_version`, `device_name`, `app_version`, `screen`, `timezone`.

## Переподключение и ошибки

При обрыве связи клиент сам переподключается с задержкой от `reconnect_delay` до `max_reconnect_delay`, заново входит в аккаунт и вызывает `on_connect`. Если сессия перестала действовать, клиент вызывает `on_session_expired` и останавливается.

| Исключение | Когда |
|---|---|
| `MaxUserApiError` | базовое для всех ошибок библиотеки |
| `ServerError` | MAX вернул ошибку, в `code` её код |
| `SessionExpiredError` | токен недействителен или сессия завершена (наследник `ServerError`) |
| `RequestTimeoutError` | нет ответа за `request_timeout` |
| `ConnectionClosedError` | запрос отправлен без соединения или соединение оборвалось |
| `InvalidResponseError` | ответ сервера не того формата |
| `UploadError` | не удалось загрузить медиа |
| `PasswordRequiredError` | для входа нужен пароль, в `challenge` подсказка |
| `RegistrationRequiredError` | аккаунта с этим номером нет |
| `LoginExpiredError` | QR-код или время на звонок истекли |

```python
from aiomaxuser import ServerError, SessionExpiredError

try:
    await client.start()
except SessionExpiredError:
    print("Нужен новый токен")
except ServerError as error:
    print(error.code, error.localized_message)
```

## Логи

Библиотека пишет логи через стандартный модуль `logging` в логгеры `aiomaxuser`, `aiomaxuser.transport`, `aiomaxuser.media` и `aiomaxuser.versions`. На уровне `DEBUG` транспорт пишет все кадры WebSocket в обе стороны (токены, коды, пароли и номера скрываются).

```python
import logging

logging.basicConfig(level=logging.INFO)
logging.getLogger("aiomaxuser.transport").setLevel(logging.DEBUG)
```

## Модели

**`Message`**

| Поле | Описание |
|---|---|
| `id`, `chat_id`, `sender_id` | ID сообщения, чата и отправителя |
| `text`, `elements`, `html` | текст, форматирование и текст в HTML |
| `attachments` | вложения |
| `time`, `date` | время отправки в мс и как `datetime` |
| `update_time`, `edit_date` | время правки |
| `status`, `is_edited`, `is_deleted` | статус сообщения |
| `reply_to`, `forwarded` | сообщение, на которое ответили, или пересланное сообщение |
| `link` | связь с другим сообщением (`MessageLink`) |
| `reactions` | реакции (`Reactions`) |
| `views`, `forwards`, `comments_count` | просмотры, пересылки и комментарии поста |
| `scheduled_time`, `scheduled_date` | когда отправится отложенное сообщение |
| `post_id` | ID поста, если это комментарий |
| `cid`, `type`, `raw` | служебные поля и исходные данные |

**`Chat`** - `id`, `type` (`ChatType.DIALOG`, `CHAT`, `CHANNEL`), `title`, `status`, `owner_id`, `participants`, `participants_count`, `admin_ids`, `icon_url`, `link`, `created`, `modified`, `join_time`, `last_message`, `pinned_message`, `unread_count`, `marked_unread`, `is_unread`, `description`, `access`, `admins`, `options`, `messages_count`, `blocked_count`, `join_requests_count`, `invited_by`, `has_bots`, `pinned_message_hidden`, `organization_ids`, `is_dialog`, `companion_id(my_id)`.

**`User`** - `id`, `first_name`, `last_name`, `full_name`, `phone`, `description`, `link`, `photo_url`, `photo_id`, `account_status`, `update_time`, `options`, `country`, `registration_time`, `web_app`, `organization_ids`, `is_contact`, `is_bot`, `is_blocked`. **`Profile`** - то же для своего аккаунта, `profile_options` и `has_password`.

**`Presence`** - `user_id`, `status`, `online`, `seen`, `last_seen`.

**`Reactions`** - `counters` (реакция → количество), `total`, `my_reaction`. **`ReactionUser`** - `user_id`, `reaction`.

**`ChatMember`** - `user`, `presence`, `read_mark`, `chat`, `blocked_by`. **`MessageViews`** - `views`, `forwards`. **`ResolvedLink`** - `chat`, `user`, `message`, `sticker_set`, `start_payload`.

**`MessageSearch`** - `results` (список `FoundMessage` с полями `message` и `highlights`), `total`, `marker`, `has_more`. **`GlobalSearch`** - `chats`, `users`.

**`BotInfo`** - `user`, `commands`, `start_text`, `start_elements`, `start_media`. **`BotLink`** - `bot_id`, `start_param`. **`Organization`** - `id`, `name`, `description`, `icon_url`.

**Вложения** - общий класс `Attachment` с полем `type`:

| Класс | Поля |
|---|---|
| `PhotoAttachment` | `photo_id`, `token`, `base_url`, `url`, `width`, `height`, `preview_data`, `thumbhash`, `is_gif`, `mp4_url` |
| `VideoAttachment` | `video_id`, `token`, `duration`, `width`, `height`, `thumbnail`, `preview_data`, `thumbhash`, `is_message`, `wave` |
| `FileAttachment` | `file_id`, `name`, `size`, `token`, `preview` |
| `AudioAttachment` | `audio_id`, `url`, `token`, `duration`, `transcription_status`, `wave` |
| `StickerAttachment` | `sticker_id`, `url`, `width`, `height`, `set_id`, `lottie_url`, `video_url`, `tags` |
| `ControlAttachment` | `event`, `user_id`, `user_ids`, `title` - системные события чата |
| `ContactAttachment` | `contact_id`, `first_name`, `last_name`, `phone`, `photo_url`, `vcard` |
| `LocationAttachment` | `latitude`, `longitude`, `zoom`, `live_period` |
| `LinkAttachment` | `share_id`, `url`, `title`, `description`, `host`, `image` |
| `PollAttachment` | `poll_id`, `title`, `answers`, `settings`, `total`, `voter_ids`, `is_closed` |
| `KeyboardAttachment` | `callback_id`, `buttons` - ряды кнопок `Button` с полями `type`, `text`, `url`, `payload`, `web_app`, `contact_id` |
| `CallAttachment` | `conversation_id`, `call_type`, `hangup_type`, `duration`, `join_link`, `user_ids` |
| `StoryReplyAttachment` | `story_id`, `owner_id`, `preview_url` |

У основных моделей есть поле `raw` с исходными данными от сервера.

## Примеры

В папке [`examples`](../../examples) лежат готовые скрипты. Они берут данные сессии из переменных окружения `MAX_TOKEN` и `MAX_DEVICE_ID`.

| Пример | Что делает |
|---|---|
| [`login.py`](../../examples/login.py) | вход по QR-коду и вывод данных сессии, нужен пакет `qrcode` |
| [`basic_usage.py`](../../examples/basic_usage.py) | вход, список чатов и вывод новых сообщений |
| [`unread_chats.py`](../../examples/unread_chats.py) | выводит все непрочитанные чаты |
| [`echo_bot.py`](../../examples/echo_bot.py) | отвечает на сообщения их же текстом, читая чат и показывая "печатает..." |
| [`send_media.py`](../../examples/send_media.py) | отправляет файлы в "Избранное" |
| [`export_history.py`](../../examples/export_history.py) | сохраняет историю чата в JSON |
| [`search_and_react.py`](../../examples/search_and_react.py) | ищет сообщения в чате и ставит на них реакцию |
| [`create_group.py`](../../examples/create_group.py) | создаёт группу, закрепляет приветствие и выводит участников |

## Обновление с версии 0.1.0

> [!WARNING]
> Версия 1.0.0 написана заново: MAX перешёл на новый протокол, и старый адрес `ws-api.oneme.ru`, на котором работала 0.1.0, больше не отвечает. API библиотеки тоже изменился, поэтому код для 0.1.0 нужно переписать.

Основные отличия:

- проект переименован: репозиторий `max-user-api` → `aiomaxuser`, импорт `max_user_api` → `aiomaxuser`, установка - `pip install aiomaxuser`;
- `UserAgentConfig` → `UserAgent`, поле `debug` убрано - используйте `logging`;
- `client.chats` - словарь `dict[int, Chat]`, а не список;
- `subscribe_to_chat` → `open_chat`;
- `on_deleted` / `on_edited` → `on_message_delete` / `on_message_edit`;
- исключения: `MaxAPIError` → `MaxUserApiError`, `InvalidTokenError` → `SessionExpiredError`.

## Структура проекта

```
├── aiomaxuser/
│   ├── api/
│   │   ├── bots.py        - боты и кнопки
│   │   ├── calls.py       - история звонков
│   │   ├── chats.py       - чаты, прочтение, закрепы, уведомления и ссылки
│   │   ├── contacts.py    - пользователи, статусы, контакты и профиль
│   │   ├── folders.py     - папки
│   │   ├── groups.py      - группы и каналы
│   │   ├── media.py       - загрузка и скачивание медиа
│   │   ├── messages.py    - история, отправка, правка, удаление
│   │   ├── polls.py       - опросы
│   │   ├── reactions.py   - реакции
│   │   ├── reports.py     - жалобы
│   │   ├── search.py      - поиск
│   │   ├── sessions.py    - сессии и пароль
│   │   ├── stickers.py    - стикеры
│   │   └── stories.py     - истории
│   ├── transport/
│   │   ├── connection.py  - WebSocket, запросы, пинги
│   │   └── protocol.py    - бинарный протокол MAX (MessagePack, LZ4)
│   ├── types/             - модели данных
│   ├── auth.py            - вход в аккаунт
│   ├── client.py          - клиент и переподключение
│   ├── config.py          - настройки
│   ├── enums.py           - перечисления
│   ├── errors.py          - исключения
│   ├── events.py          - обработка событий
│   ├── formatting.py      - HTML-форматирование
│   └── versions.py        - автообновление версии MAX
├── examples/              - примеры
└── pyproject.toml
```
