import asyncio

from max_user_api import Client, Config


async def main():
    config = Config(
        token="YOUR_TOKEN_HERE",
        device_id="YOUR_DEVICE_ID_HERE",
        debug=True,  # Optional: prints all WebSocket messages
    )

    async with Client(config) as client:
        print(f"Logged in as: {client.me.first_name} {client.me.last_name} (ID: {client.me.id})")

        print("\nAvailable chats:")
        for chat in client.chats:
            print(f"- {chat.title or 'Personal chat'} (ID: {chat.id}, type: {chat.type})")

        if client.chats:
            chat_id = client.chats[0].id
            await client.subscribe_to_chat(chat_id)
            print(f"\nSubscribed to chat {chat_id}")

        @client.on_message
        async def handle_message(message):
            sender = message.sender_id
            text = message.text or "(no text)"
            print(f"New message in chat {message.chat_id} from {sender}: {text}")

        # Keep the script running
        await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
