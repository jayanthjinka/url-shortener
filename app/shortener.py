import secrets
import string
from app.database import get_original_url

characters = string.ascii_letters + string.digits

def generate_short_code():
    while True:
        short_code = ''.join(secrets.choice(characters) for _ in range(6))

        if get_original_url(short_code) is None:
            return short_code
