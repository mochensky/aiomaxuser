import asyncio
import os

from aiomaxuser import Client, Config


async def main() -> None:
    config = Config(token=os.environ["MAX_TOKEN"], device_id=os.environ["MAX_DEVICE_ID"], ghost_mode=True)

    async with Client(config) as client:
        for chat in await client.load_all_chats():
            if not chat.is_unread:
                continue
            title = chat.title
            if chat.is_dialog:
                user = await client.get_user(chat.companion_id(client.me.id) or client.me.id)
                title = user.full_name if user else str(chat.id)
            text = chat.last_message.text if chat.last_message else ""
            print(f"{title}: {chat.unread_count} unread, last message: {text[:80]}")


if __name__ == "__main__":
    asyncio.run(main())
