import asyncio
import json
import os
import sys

from aiomaxuser import Client, Config


async def main(chat_id: int, limit: int) -> None:
    config = Config(token=os.environ["MAX_TOKEN"], device_id=os.environ["MAX_DEVICE_ID"], ghost_mode=True)

    async with Client(config) as client:
        messages = []
        async for message in client.iter_history(chat_id):
            messages.append(message)
            if len(messages) == limit:
                break
        messages.reverse()
        users = {user.id: user.full_name for user in await client.get_users({m.sender_id for m in messages})}
        export = [
            {
                "id": message.id,
                "date": message.date.isoformat() if message.date else None,
                "sender": users.get(message.sender_id, message.sender_id),
                "html": message.html,
                "attachments": [attachment.type.value for attachment in message.attachments],
            }
            for message in messages
        ]

    with open(f"history_{chat_id}.json", "w", encoding="utf-8") as file:
        json.dump(export, file, ensure_ascii=False, indent=2)
    print(f"{len(export)} messages saved to history_{chat_id}.json")


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 100))
