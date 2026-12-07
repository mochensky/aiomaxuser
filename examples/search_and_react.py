import asyncio
import os
import sys

from aiomaxuser import Client, Config


async def main(chat_id: int, query: str, reaction: str) -> None:
    config = Config(token=os.environ["MAX_TOKEN"], device_id=os.environ["MAX_DEVICE_ID"], ghost_mode=True)

    async with Client(config) as client:
        page = await client.search_messages(chat_id, query)
        print(f"Found {page.total} message(s)")
        while True:
            for found in page.results:
                reactions = await client.add_reaction(chat_id, found.message.id, reaction)
                print(f"{found.message.id}: {found.message.text[:60]!r} -> {reactions.counters}")
            if not page.has_more:
                break
            page = await client.search_messages(chat_id, query, marker=page.marker)


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]), sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "👍"))
