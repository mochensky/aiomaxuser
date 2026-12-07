# aiomaxuser

Асинхронная Python-библиотека для пользовательского API мессенджера [MAX](https://max.ru). Подключается к MAX от имени вашего аккаунта так же, как веб-версия web.max.ru, и позволяет читать и отправлять сообщения, работать с чатами, медиа и событиями в реальном времени.

> [!NOTE]
> Это неофициальная библиотека, она не связана с разработчиками MAX. Используйте её только со своим аккаунтом.

## Содержание

- **Начало работы**
  - [Возможности](#возможности)
  - [Установка](#установка)
  - [Данные сессии MAX](#данные-сессии-max)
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

- **Новый бинарный протокол MAX** — MessagePack и LZ4, как в актуальном веб-клиенте.
- **Поведение как у браузера** — заголовки, порядок запросов и версия веб-клиента повторяют web.max.ru, версия MAX обновляется автоматически.
- **Сообщения** — история, отправка, ответы, пересылка, правка, удаление, закрепы и просмотры постов.
- **Реакции и поиск** — реакции на сообщения, поиск по чату, по всем сообщениям и глобальный.
- **Группы и каналы** — создание, название, аватар, участники, выход, удаление и очистка истории.
- **Контакты и профиль** — добавление, переименование, блокировка, поиск по номеру и редактирование профиля.
- **Форматирование** — жирный, курсив, подчёркнутый, зачёркнутый, моноширинный текст, цитаты и ссылки через HTML в обе стороны.
- **Медиа** — загрузка фото, видео и файлов, получение ссылок и скачивание вложений.
- **События в реальном времени** — новые, отредактированные и удалённые сообщения, статусы в сети.
- **Чаты и пользователи** — список чатов, профили, статусы, отметка о прочтении, «печатает...».
- **Режим призрака** — аккаунт не отображается в сети.
- **SOCKS5-прокси** — и для WebSocket, и для загрузки медиа.
- **Автопереподключение** — с нарастающей задержкой и событием об истечении сессии.
- **Полная типизация** — модели на dataclass, перечисления и `py.typed`.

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
5. В ключе `__oneme_auth` найдите поле `token` — это токен.
6. Ключ `__oneme_device_id` — это device ID.

> [!IMPORTANT]
> Токен привязан к сессии браузера: если выйти из MAX в браузере, токен перестанет действовать. Удобно войти в MAX в отдельном профиле браузера и просто закрыть вкладку. Никому не передавайте токен — он даёт полный доступ к аккаунту.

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

Чат с ID `0` — это «Избранное» вашего аккаунта, в него удобно отправлять тестовые сообщения.

## Конфигурация

Все настройки передаются в `Config`:

| Поле | По умолчанию | Описание |
|---|---|---|
| `token` | — | токен сессии MAX |
| `device_id` | — | device ID сессии MAX |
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
| `chats` | чаты, загруженные при входе: `dict[int, Chat]` |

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
| `on_presence` | `Presence` | пользователь появился в сети или вышел из неё |
| `on_connect` | — | клиент подключился и вошёл в аккаунт (в том числе после переподключения) |
| `on_disconnect` | `str` — причина | соединение потеряно |
| `on_session_expired` | `SessionExpiredError` | сессия MAX больше не действует, клиент остановлен |
| `on_raw` | `Frame` | любое событие от сервера, для того, чего ещё нет в библиотеке |

Сообщения, отправленные из этого же клиента, MAX обратно не присылает, а сообщения с других устройств аккаунта приходят как обычные.

## Чаты

| Метод | Описание |
|---|---|
| `await get_chats(chat_ids)` | получить чаты по ID |
| `await get_chat(chat_id, refresh=False)` | получить чат из кэша или с сервера |
| `await open_chat(chat_id)` | «открыть» чат, как это делает веб-клиент |
| `await close_chat(chat_id)` | «закрыть» чат |
| `await read_chat(chat_id)` | отметить чат прочитанным до последнего сообщения |
| `await mark_read(chat_id, message_id, time)` | отметить прочитанным до конкретного сообщения |
| `await send_typing(chat_id, action=TypingAction.TEXT)` | показать «печатает...» или «отправляет фото / видео / файл» |
| `await pin_message(chat_id, message_id, notify=False)` | закрепить сообщение |
| `await unpin_message(chat_id)` | открепить сообщение |
| `await mute_chat(chat_id, duration=None)` | отключить уведомления на `duration` секунд или навсегда |
| `await unmute_chat(chat_id)` | включить уведомления |
| `await resolve_link(link)` | узнать, на какой чат или пользователя ведёт ссылка MAX |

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
| `await get_members(chat_id, limit=50)` | участники со статусами в сети: `list[ChatMember]` |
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
| `await rename_contact(user_id, first_name, last_name="")` | переименовать контакт |
| `await remove_contact(user_id)` | удалить из контактов |
| `await block_user(user_id)` | заблокировать пользователя |
| `await unblock_user(user_id)` | разблокировать пользователя |
| `await update_profile(first_name=None, last_name=None, description=None)` | изменить имя и описание своего профиля, не переданные поля не меняются |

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
| `await get_message(chat_id, message_id)` | одно сообщение по ID |
| `await get_messages(chat_id, message_ids)` | несколько сообщений по ID |
| `await get_message_views(chat_id, message_ids)` | просмотры и пересылки постов канала: `dict[int, MessageViews]` |
| `await send_message(chat_id, text, ...)` | отправить сообщение |
| `await forward_message(chat_id, from_chat_id, message_id)` | переслать сообщение |
| `await edit_message(chat_id, message_id, text, ...)` | отредактировать сообщение |
| `await delete_messages(chat_id, message_ids, for_everyone=True)` | удалить сообщения |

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

> [!TIP]
> Если не передавать `attachments` в `edit_message`, вложения сообщения сохраняются и меняется только текст. Переданный список заменяет вложения целиком, а `attachments=[]` удаляет их.

## Реакции

| Метод | Описание |
|---|---|
| `await add_reaction(chat_id, message_id, reaction)` | поставить реакцию-эмодзи, например `"👍"` |
| `await remove_reaction(chat_id, message_id)` | убрать свою реакцию |
| `await get_reactions(chat_id, message_ids)` | реакции на сообщения: `dict[int, Reactions]` |
| `await get_reaction_users(chat_id, message_id, limit=100)` | кто и какую реакцию поставил |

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

`upload(file)` сам выбирает фото, видео или файл по расширению.

| Метод | Описание |
|---|---|
| `await upload(file, name=None)` | загрузить с автоопределением типа |
| `await upload_photo(file, name=None)` | загрузить фото |
| `await upload_video(file, name=None)` | загрузить видео |
| `await upload_file(file, name=None)` | загрузить файл |
| `await get_attachment_url(chat_id, message_id, attachment)` | ссылка на скачивание вложения |
| `await get_video_urls(chat_id, message_id, video)` | все качества видео |
| `await download_attachment(chat_id, message_id, attachment, destination=None)` | скачать вложение в память или в файл |
| `await download(url, destination=None)` | скачать по ссылке |

```python
for attachment in message.attachments:
    path = await client.download_attachment(message.chat_id, message.id, attachment, f"downloads/{message.id}")
```

Файлы загружаются и скачиваются потоково, поэтому даже большие файлы не загружаются в память целиком.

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

Клиент представляется MAX как веб-клиент в Яндекс Браузере. При `auto_update_version=True` при каждом запуске библиотека получает актуальную версию веб-клиента с web.max.ru, а если не получилось — использует значение из `UserAgent`.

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

Библиотека пишет логи через стандартный модуль `logging` в логгеры `aiomaxuser`, `aiomaxuser.transport`, `aiomaxuser.media` и `aiomaxuser.versions`. На уровне `DEBUG` транспорт пишет все кадры WebSocket в обе стороны (токен скрывается).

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
| `cid`, `type`, `raw` | служебные поля и исходные данные |

**`Chat`** — `id`, `type` (`ChatType.DIALOG`, `CHAT`, `CHANNEL`), `title`, `status`, `owner_id`, `participants`, `participants_count`, `admin_ids`, `icon_url`, `link`, `created`, `modified`, `join_time`, `last_message`, `pinned_message`, `is_dialog`, `companion_id(my_id)`.

**`User`** — `id`, `first_name`, `last_name`, `full_name`, `phone`, `description`, `link`, `photo_url`, `photo_id`, `account_status`, `update_time`, `options`. **`Profile`** — то же для своего аккаунта и `profile_options`.

**`Presence`** — `user_id`, `status`, `online`, `seen`, `last_seen`.

**`Reactions`** — `counters` (реакция → количество), `total`, `my_reaction`. **`ReactionUser`** — `user_id`, `reaction`.

**`ChatMember`** — `user`, `presence`, `read_mark`. **`MessageViews`** — `views`, `forwards`. **`ResolvedLink`** — `chat`, `user`.

**`MessageSearch`** — `results` (список `FoundMessage` с полями `message` и `highlights`), `total`, `marker`, `has_more`. **`GlobalSearch`** — `chats`, `users`.

**Вложения** — общий класс `Attachment` с полем `type`:

| Класс | Поля |
|---|---|
| `PhotoAttachment` | `photo_id`, `token`, `base_url`, `url`, `width`, `height`, `preview_data` |
| `VideoAttachment` | `video_id`, `token`, `duration`, `width`, `height`, `thumbnail`, `preview_data` |
| `FileAttachment` | `file_id`, `name`, `size`, `token` |
| `AudioAttachment` | `audio_id`, `url`, `token`, `duration`, `transcription_status` |
| `StickerAttachment` | `sticker_id`, `url`, `width`, `height` |
| `ControlAttachment` | `event`, `user_id`, `user_ids` — системные события чата |

У всех моделей есть поле `raw` с исходными данными от сервера.

## Примеры

В папке [`examples`](../../examples) лежат готовые скрипты. Они берут данные сессии из переменных окружения `MAX_TOKEN` и `MAX_DEVICE_ID`.

| Пример | Что делает |
|---|---|
| [`basic_usage.py`](../../examples/basic_usage.py) | вход, список чатов и вывод новых сообщений |
| [`echo_bot.py`](../../examples/echo_bot.py) | отвечает на сообщения их же текстом, читая чат и показывая «печатает...» |
| [`send_media.py`](../../examples/send_media.py) | отправляет файлы в «Избранное» |
| [`export_history.py`](../../examples/export_history.py) | сохраняет историю чата в JSON |
| [`search_and_react.py`](../../examples/search_and_react.py) | ищет сообщения в чате и ставит на них реакцию |
| [`create_group.py`](../../examples/create_group.py) | создаёт группу, закрепляет приветствие и выводит участников |

## Обновление с версии 0.1.0

> [!WARNING]
> Версия 1.0.0 написана заново: MAX перешёл на новый протокол, и старый адрес `ws-api.oneme.ru`, на котором работала 0.1.0, больше не отвечает. API библиотеки тоже изменился, поэтому код для 0.1.0 нужно переписать.

Основные отличия:

- проект переименован: репозиторий `max-user-api` → `aiomaxuser`, импорт `max_user_api` → `aiomaxuser`, установка — `pip install aiomaxuser`;
- `UserAgentConfig` → `UserAgent`, поле `debug` убрано — используйте `logging`;
- `client.chats` — словарь `dict[int, Chat]`, а не список;
- `subscribe_to_chat` → `open_chat`;
- `on_deleted` / `on_edited` → `on_message_delete` / `on_message_edit`;
- исключения: `MaxAPIError` → `MaxUserApiError`, `InvalidTokenError` → `SessionExpiredError`.

## Структура проекта

```
├── aiomaxuser/
│   ├── api/
│   │   ├── chats.py       — чаты, прочтение, закрепы, уведомления и ссылки
│   │   ├── contacts.py    — пользователи, статусы, контакты и профиль
│   │   ├── groups.py      — группы и каналы
│   │   ├── media.py       — загрузка и скачивание медиа
│   │   ├── messages.py    — история, отправка, правка, удаление
│   │   ├── reactions.py   — реакции
│   │   └── search.py      — поиск
│   ├── transport/
│   │   ├── connection.py  — WebSocket, запросы, пинги
│   │   └── protocol.py    — бинарный протокол MAX (MessagePack, LZ4)
│   ├── types/             — модели данных
│   ├── client.py          — клиент, события, переподключение
│   ├── config.py          — настройки
│   ├── enums.py           — перечисления
│   ├── errors.py          — исключения
│   ├── formatting.py      — HTML-форматирование
│   └── versions.py        — автообновление версии MAX
├── examples/              — примеры
└── pyproject.toml
```
