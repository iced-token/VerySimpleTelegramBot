"""
Echo bot written in simple python
This is really all there is to it
"""

from bot import Bot
import os

TOKEN = os.getenv('TOKEN')
WEBHOOK_URL = os.getenv('WEBHOOK_URL')
WEBHOOK_PATH = os.getenv('WEBHOOK_PATH')
SECRET_TOKEN = os.getenv('SECRET_TOKEN')

options = {
        "allowed_updates": "[message]"
}

bot = Bot(token=TOKEN, 
          webhook_url=WEBHOOK_URL, 
          webhook_path=WEBHOOK_PATH, 
          secret_token=SECRET_TOKEN, 
          **options)

def handle_update(update):
    bot.action('sendMessage', text=update['message']['text'], chat_id=update['message']['chat']['id'])

bot.on_update(handle_update)

def middleware(environ):
    print(environ['PATH_INFO'])

bot.middleware(middleware)

bot.start()

# for production
# application = bot.get_wsgi()
