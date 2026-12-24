import asyncio
from getpass import getpass

import qrcode

from aiomaxuser import Auth, LoginExpiredError, PasswordRequiredError


async def main() -> None:
    async with Auth() as auth:
        while True:
            qr = await auth.create_qr()
            code = qrcode.QRCode()
            code.add_data(qr.link)
            code.print_ascii(invert=True)
            print("Scan the code in the MAX app: Settings - Devices")
            try:
                credentials = await auth.wait_qr(qr)
                break
            except LoginExpiredError:
                print("The code has expired, here is a new one")
            except PasswordRequiredError as error:
                password = getpass(f"Password (hint: {error.challenge.hint or 'none'}): ")
                credentials = await auth.check_password(error.challenge, password)
                break

    print(f"MAX_TOKEN={credentials.token}")
    print(f"MAX_DEVICE_ID={credentials.device_id}")


if __name__ == "__main__":
    asyncio.run(main())
