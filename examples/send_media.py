import asyncio
import os
import sys

from aiomaxuser import Client, Config

SAVED_MESSAGES = 0


async def main(paths: list[str]) -> None:
    config = Config(token=os.environ["MAX_TOKEN"], device_id=os.environ["MAX_DEVICE_ID"])

    async with Client(config) as client:
        attachments = [await client.upload(path) for path in paths]
        message = await client.send_message(
            SAVED_MESSAGES,
            "Files from <i>aiomaxuser</i>",
            parse_mode="html",
            attachments=attachments,
        )
        print(f"Message {message.id} sent with {len(message.attachments)} attachment(s)")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
