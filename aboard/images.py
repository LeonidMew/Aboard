import io
import os
import warnings

from django.core.files.base import ContentFile
from django.utils.translation import gettext as _
from PIL import Image, ImageOps, UnidentifiedImageError


COVER_WIDTHS = (400, 800, 1200)


class CoverImageError(Exception):
    pass


def cover_variant_name(cover_name, width):
    stem = os.path.splitext(cover_name)[0]
    return f'{stem}-{width}.webp'


def cover_srcset(cover):
    if not cover:
        return ''
    sources = []
    for width in COVER_WIDTHS:
        name = cover_variant_name(cover.name, width)
        if cover.storage.exists(name):
            sources.append(f'{cover.storage.url(name)} {width}w')
    if not sources:
        name = cover_variant_name(cover.name, 'original')
        if cover.storage.exists(name):
            return cover.storage.url(name)
    return ', '.join(sources)


def validate_cover_upload(uploaded):
    try:
        uploaded.seek(0)
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(uploaded) as image:
                if getattr(image, 'is_animated', False):
                    raise CoverImageError(_('Анимированные обложки не поддерживаются.'))
                image.load()
    except CoverImageError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise CoverImageError(_('Не удалось прочитать изображение обложки или оно слишком велико.')) from exc
    finally:
        uploaded.seek(0)


def generate_cover_variants(cover):
    variants = []
    try:
        cover.open('rb')
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(cover) as source:
                if getattr(source, 'is_animated', False):
                    raise CoverImageError(_('Анимированные обложки не поддерживаются.'))
                source.load()
                image = ImageOps.exif_transpose(source)
                if image.mode in {'RGBA', 'LA'} or (image.mode == 'P' and 'transparency' in image.info):
                    image = image.convert('RGBA')
                elif image.mode != 'RGB':
                    image = image.convert('RGB')
                widths = [width for width in COVER_WIDTHS if image.width >= width]
                if not widths:
                    output = io.BytesIO()
                    image.save(output, format='WEBP', quality=82, method=6)
                    variants.append(('original', output.getvalue()))
                for width in widths:
                    height = max(1, round(image.height * width / image.width))
                    resized = image.resize((width, height), Image.Resampling.LANCZOS)
                    output = io.BytesIO()
                    resized.save(output, format='WEBP', quality=82, method=6)
                    variants.append((width, output.getvalue()))
    except CoverImageError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise CoverImageError(_('Не удалось обработать изображение обложки или оно слишком велико.')) from exc
    finally:
        cover.close()

    for width, content in variants:
        name = cover_variant_name(cover.name, width)
        cover.storage.delete(name)
        cover.storage.save(name, ContentFile(content))
    return [width for width, content in variants]
