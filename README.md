# aiomaxuser

Асинхронная Python-библиотека для пользовательского API мессенджера [MAX](https://max.ru): подключается к MAX от имени вашего аккаунта, как веб-версия web.max.ru, и даёт полный доступ к сообщениям, чатам, медиа и событиям в реальном времени.

> [!NOTE]
> Это неофициальная библиотека, она не связана с разработчиками MAX. Автор не несёт ответственности за аккаунты и их возможные блокировки, используйте на свой страх и риск.

## Документация:
 - ### [Русский](https://github.com/mochensky/aiomaxuser/blob/main/README/ru/README.md)
 - ### [English](https://github.com/mochensky/aiomaxuser/blob/main/README/en/README.md)

## Что умеет

- работает на актуальном бинарном протоколе MAX и ведёт себя как браузер, версия MAX обновляется автоматически;
- читает историю, отправляет, пересылает, редактирует, удаляет и закрепляет сообщения, отвечает на них и ставит реакции;
- ищет по чатам, по всем сообщениям и глобально;
- создаёт группы и каналы и управляет ими: название, аватар, участники, выход и удаление;
- работает с контактами, блокировкой и своим профилем;
- переводит форматирование MAX в HTML и обратно: жирный, курсив, ссылки, цитаты и другое;
- загружает фото, видео и файлы и скачивает вложения потоково;
- присылает события о новых, отредактированных и удалённых сообщениях и статусах в сети;
- умеет отмечать чаты прочитанными и показывать «печатает...»;
- режим призрака: аккаунт не отображается в сети;
- SOCKS5-прокси, автопереподключение и полная типизация.

## Установка

```bash
pip install aiomaxuser
```

## Пример

```python
import asyncio

from aiomaxuser import Client, Config, Message


async def main() -> None:
    async with Client(Config(token="ваш_токен", device_id="ваш_device_id")) as client:

        @client.on_message
        async def echo(message: Message) -> None:
            if message.sender_id != client.me.id:
                await client.send_message(message.chat_id, message.html, parse_mode="html", reply_to=message.id)

        await client.idle()


asyncio.run(main())
```

Как получить токен и device ID, а также описание всех возможностей — в [документации](https://github.com/mochensky/aiomaxuser/blob/main/README/ru/README.md).

## Также

[max2tg](https://github.com/mochensky/max2tg) — готовый мост между MAX и Telegram от меня: пересылает сообщения из MAX в Telegram и позволяет отвечать обратно. Подойдёт, если нужна пересылка без написания кода.

## Лицензия

MIT
