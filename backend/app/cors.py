"""Optional exact-origin browser policy; the existing BFF needs no CORS."""
import os
from urllib.parse import urlsplit

from fastapi.middleware.cors import CORSMiddleware


def frontend_origin():
    raw = os.environ.get('FRONTEND_URL', '')
    if not raw:
        return None
    try:
        parsed = urlsplit(raw)
        parsed.port  # Reject malformed ports, even before any request arrives.
        valid = (parsed.scheme == 'https' and parsed.hostname and
                 parsed.username is None and parsed.password is None and
                 parsed.path in ('', '/') and not parsed.query and not parsed.fragment and
                 not any(c in raw for c in '* ,?#\\') and not any(c.isspace() for c in raw))
    except ValueError:
        valid = False
    if not valid:
        raise ValueError('FRONTEND_URL must be one exact HTTPS origin')
    return raw.rstrip('/')


def configure_cors(app):
    origin = frontend_origin()
    if origin:
        app.add_middleware(CORSMiddleware, allow_origins=[origin],
                           allow_methods=['POST'],
                           allow_headers=['Authorization', 'Content-Type'],
                           allow_credentials=False, max_age=600)
