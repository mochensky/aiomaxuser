import asyncio
import os
import sys

from aiomaxuser import Client, Config


async def main(title: str, user_ids: list[int]) -> None:
    config = Config(token=os.environ["MAX_TOKEN"], device_id=os.environ["MAX_DEVICE_ID"])

    async with Client(config) as client:
        group = await client.create_group(title, user_ids)
        print(f"Group {group.title!r} created with ID {group.id}")

        welcome = await client.send_message(
            group.id,
            "<b>Welcome!</b> This group was created with <i>aiomaxuser</i>.",
            parse_mode="html",
        )
        await client.pin_message(group.id, welcome.id)

        for member in await client.get_members(group.id):
            status = "online" if member.presence and member.presence.online else "offline"
            print(f"{member.user.full_name}: {status}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], [int(user_id) for user_id in sys.argv[2:]]))
