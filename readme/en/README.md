# max-user-api

Asynchronous user API library for the [MAX messenger](https://max.ru).

This is an **unofficial** library that connects to the [MAX messenger](https://max.ru) WebSocket API. It allows authentication, retrieval of profile information, chats, contacts, real-time message receiving (including edits and deletions), and downloading of photos, videos, and files.

## Features

- WebSocket connection with automatic reconnection
- Authentication using `token` and `device_id`
- Retrieval of user profile, chats, and contacts
- Real-time message handling (new, edited, deleted)
- Subscription to specific chats for incoming messages
- Obtaining direct links to photos, videos, and files
- Debug mode and customizable `User-Agent`

## Installation

The library requires Python ≥ 3.10 and `websockets==10.1`.

```bash
pip install websockets==10.1
```

Then install the library from the repository:

```bash
git clone https://github.com/mochensky/max-user-api.git
```

```bash
cd max-user-api
```

```bash
pip install .
```

## Obtaining credentials

The library requires:
- `token` — authentication token
- `device_id` — device identifier

These values can be obtained by inspecting network traffic in the official web client (https://web.max.ru)

Alternative method: after successfully logging in at https://web.max.ru, the `token` and `device_id` are stored in the browser's Local Storage.

## Basic usage

A simple example of authentication, retrieving chats and handling new messages is available here:

[examples/basic_usage.py](examples/basic_usage.py)

More advanced examples will be added later.

## License

MIT License (see [LICENSE](../../LICENSE))