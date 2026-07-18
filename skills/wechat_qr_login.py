"""
WeChat QR login script - fetches QR code, generates image, polls for confirmation.
Run in PTY terminal so user can see status.
"""
import asyncio
import sys
import os
import time

sys.path.insert(0, r'C:\Users\state\AppData\Local\hermes\hermes-agent')

from hermes_constants import get_hermes_home
from gateway.platforms.weixin import qr_login, ILINK_BASE_URL, _api_get, save_weixin_account

async def main():
    print("正在获取微信二维码...")
    result = await qr_login(str(get_hermes_home()), bot_type='3', timeout_seconds=480)
    if result:
        print(f'\n✅ 微信连接成功！')
        print(f'   account_id: {result["account_id"]}')
    else:
        print('\n❌ 微信登录失败或超时')

asyncio.run(main())
