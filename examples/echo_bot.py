import asyncio
import os

from aiomaxuser import Client, Config, Message, TypingAction

SAVED_MESSAGES = 0


async def main() -> None:
    config = Config(token=os.environ["MAX_TOKEN"], device_id=os.environ["MAX_DEVICE_ID"], ghost_mode=True)

    async with Client(config) as client:

        @client.on_message
        async def echo(message: Message) -> None:
            if message.chat_id == SAVED_MESSAGES or message.sender_id == client.me.id or not message.text:
                return
            await client.read_chat(message.chat_id)
            await client.send_typing(message.chat_id, TypingAction.TEXT)
            await asyncio.sleep(1)
            await client.send_message(message.chat_id, f"<b>Echo:</b> {message.html}", parse_mode="html", reply_to=message.id)

        await client.idle()


if __name__ == "__main__":
    asyncio.run(main())
