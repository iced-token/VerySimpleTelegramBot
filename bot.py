import requests
import json

from urllib.parse import quote
from typing import Callable

import logging

# exceptions
class BaseTelegramBotException(Exception): pass
class SetWebhookException(BaseTelegramBotException): pass

TELEGRAM_API_URL = 'https://api.telegram.org'

def read_environ_body(environ):
    """
    completely reads the body of environ
    """

    try:
        length = int(environ.get("CONTENT_LENGTH", 0))
    except (ValueError, TypeError):
        length = 0

    body = environ["wsgi.input"].read(length)
    data = json.loads(body or "{}")

    return data

class Bot:

    def __init__(self, token: str, webhook_url: str, webhook_path: str, secret_token: str = None, **kwargs) -> None:
        self.token = token
        self.webhook_url = webhook_url
        self.webhook_path = webhook_path
        if secret_token: kwargs['secret_token'] = secret_token
        self.options = kwargs

    def on_update(self, on_update: Callable) -> None:
        """
        this bot will call the on_update function whenever telegram sends a request to your webhook
        """

        self._on_update = on_update

    def middleware(self, middleware: Callable) -> None:
        """
        set up middleware that gets called when any request is sent and gets passed environ
        """

        self._middleware = middleware

    def setup(self):
        options_string = ''
        for key, value in self.options.items():
            options_string += "&{}={}".format(quote(key), quote(value)) 

        url = (f'{TELEGRAM_API_URL}/bot{self.token}/setWebhook' +
               f'?url={self.webhook_url + self.webhook_path}{options_string}')

        response = requests.get(url).json()
        if not response['ok']:
            raise SetWebhookException('failed to set webhook: ' + response['description'])

    def stop(self):
        response = requests.get(f'{TELEGRAM_API_URL}/bot{self.token}/deleteWebhook').json()
        if not response['ok']:
            raise SetWebhookException('failed to delete webhook')

    def get_wsgi(self) -> Callable:
        """
        get the WSGI function for your bot
        """

        self.setup()
        
        import atexit
        atexit.register(self.stop)

        def application(environ, start_response):

            if self._middleware:
                self._middleware(environ)

            if environ['PATH_INFO'] == self.webhook_path:

                if (not self.options.get('secret_token') is None 
                    and environ.get('HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN') != self.options['secret_token']):

                    start_response('403 FORBIDDEN', [])
                    return []

                update = read_environ_body(environ)
                self._on_update(update)

            start_response('200 OK', [])
            return []

        return application

    def start(self, port: int =8000) -> None:
        """
        start bot (dev)
        """

        logging.info('starting localhost server at port', port)

        from wsgiref.simple_server import make_server
        httpd = make_server('localhost', port, self.get_wsgi())
        httpd.serve_forever()

    def action(self, method, **parameters):
        """
        sends a method to telegram bot api, you can see the full list at https://core.telegram.org/bots/api#available-methods
        parameters are passed as kwargs
        method is the name of the method
        """

        options_string = '?' + '&'.join([f'{key}={value}' for key, value in parameters.items()])
        url = TELEGRAM_API_URL + f'/bot{self.token}/{method}' + options_string
        response = requests.get(url).json()
        return response
