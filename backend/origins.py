"""Website addresses that may call this API.

FRONTEND_ORIGIN holds the main address (several may be separated by commas).
Each address is accepted with and without "www.", because visitors use both.
Nothing else is accepted.
"""
import os, re
from urllib.parse import urlsplit

def configured_origins():
    return [o.strip().rstrip('/') for o in os.environ['FRONTEND_ORIGIN'].split(',') if o.strip()]

def www_pair(origin):
    parts=urlsplit(origin)
    host=parts.hostname or ''
    if '.' not in host or re.fullmatch(r'[\d.]+',host):return None
    other=host[4:] if host.startswith('www.') else 'www.'+host
    if '.' not in other:return None
    return f'{parts.scheme}://{other}'+(f':{parts.port}' if parts.port else '')

def allowed_origins():
    result=[]
    for origin in configured_origins():
        for item in (origin,www_pair(origin)):
            if item and item not in result:result.append(item)
    return result

def primary_origin():
    return configured_origins()[0]
