"""Pictures kept in the database: product photos (public) and intruder photos (private).

They are stored in the `media` collection, not on disk, so a database backup holds
everything and the server needs no upload folder. Every picture is opened, checked,
turned upright, made smaller and saved again as JPEG before it is kept; anything that
is not a real image is refused.
"""
import asyncio
import io

from bson.binary import Binary
from fastapi import APIRouter, HTTPException, Response
from PIL import Image, ImageOps

from app_common import iso, new_id
from db import db

router = APIRouter(prefix='/api')

MAX_PIXELS = 40_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


class BadImage(ValueError):
    pass


def _process(raw, max_side, quality):
    try:
        with Image.open(io.BytesIO(raw)) as probe:
            probe.verify()
        image = Image.open(io.BytesIO(raw))
        if image.width * image.height > MAX_PIXELS:
            raise BadImage('too large')
        image = ImageOps.exif_transpose(image)
        if image.mode in ('RGBA', 'LA', 'P'):
            # A cut-out product photo: put it on white instead of black.
            image = image.convert('RGBA')
            canvas = Image.new('RGB', image.size, (255, 255, 255))
            canvas.paste(image, mask=image.split()[-1])
            image = canvas
        else:
            image = image.convert('RGB')
        image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        image.save(out, 'JPEG', quality=quality, optimize=True, progressive=True)
        return out.getvalue(), image.width, image.height
    except BadImage:
        raise
    except Exception as error:
        raise BadImage(str(error)) from error


async def save_image(raw, kind, owner_id=None, max_side=1200, quality=84, expires=None):
    """Checks and stores one picture. Returns its id. Raises BadImage when the bytes are not a usable image."""
    data, width, height = await asyncio.to_thread(_process, raw, max_side, quality)
    doc = {'id': new_id(), 'kind': kind, 'owner_id': owner_id, 'content_type': 'image/jpeg',
           'data': Binary(data), 'size': len(data), 'width': width, 'height': height, 'created_at': iso()}
    if expires:
        doc['expires_at'] = expires   # removed by the database on that date (see app_seed.py)
    await db.media.insert_one(doc)
    return doc['id']


async def load_image(media_id, kind):
    if not media_id:
        return None
    doc = await db.media.find_one({'id': media_id, 'kind': kind})
    return bytes(doc['data']) if doc else None


async def delete_images(ids):
    ids = [i for i in ids if i]
    if ids:
        await db.media.delete_many({'id': {'$in': ids}})


def media_url(media_id):
    return f'/api/media/{media_id}'


@router.get('/media/{media_id}')
async def public_media(media_id: str):
    """Product photos only. Private pictures are served by the endpoints that check who is asking."""
    data = await load_image(media_id[:60], 'product')
    if data is None:
        raise HTTPException(404, 'Imagem não encontrada')
    return Response(data, media_type='image/jpeg',
                    headers={'Cache-Control': 'public, max-age=31536000, immutable', 'Cross-Origin-Resource-Policy': 'cross-origin'})
