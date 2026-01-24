import asyncio

from max_user_api import Client, Config


async def main():
    config = Config(
        token="YOUR_TOKEN_HERE",
        device_id="YOUR_DEVICE_ID_HERE",
        debug=True,  # Опционально: выводит все WebSocket-сообщения
    )

    async with Client(config) as client:
        print(f"Успешный вход: {client.me.first_name} {client.me.last_name} (ID: {client.me.id})")

        print("\nДоступные чаты:")
        for chat in client.chats:
            print(f"- {chat.title or 'Личный чат'} (ID: {chat.id}, тип: {chat.type})")

        if client.chats:
            chat_id = client.chats[0].id
            await client.subscribe_to_chat(chat_id)
            print(f"\nПодписались на чат {chat_id}")

        @client.on_message
        async def handle_message(message):
            sender = message.sender_id
            text = message.text or "(без текста)"
            print(f"Новое сообщение в чате {message.chat_id} от {sender}: {text}")

        # Держим скрипт запущенным
        await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
