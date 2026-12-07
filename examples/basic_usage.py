import asyncio
import os

from aiomaxuser import Client, Config, Message


async def main() -> None:
    config = Config(token=os.environ["MAX_TOKEN"], device_id=os.environ["MAX_DEVICE_ID"])

    async with Client(config) as client:
        print(f"Logged in as {client.me.full_name} (ID: {client.me.id})")

        for chat in client.chats.values():
            print(f"{chat.id:>20}  {chat.type.value:<8} {chat.title or '-'}")

        @client.on_message
        async def handle_message(message: Message) -> None:
            print(f"[{message.chat_id}] {message.sender_id}: {message.text}")

        await client.idle()


if __name__ == "__main__":
    asyncio.run(main())
