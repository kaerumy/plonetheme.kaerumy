# -*- coding: utf-8 -*-
"""Output filter that converts ``data-picturevariant`` images using the
allowed image sizes (Image Handling Settings).

Images inserted by the TinyMCE dialog with this add-on carry
``data-picturevariant`` values that come from ``plone.allowed_sizes`` and
are therefore not present in the stock ``plone.picture_variants`` registry
record. The stock ``picture_variants`` filter would leave such images
untouched; this filter runs before it, understands both the registry
variants (legacy content) and the allowed-size variants, and clears the
picture-variant attributes afterwards so the stock filter does not convert
the already-processed images a second time.
"""

from .image_sizes import allowed_sizes_picture_variants
from bs4 import BeautifulSoup
from plone.base.utils import safe_text
from plone.namedfile.picture import get_picture_variants
from plone.outputfilters.filters.picture_variants import PictureVariantsFilter


class AllowedSizesPictureVariantsFilter(PictureVariantsFilter):
    order = 699

    def __init__(self, context=None, request=None):
        super().__init__(context=context, request=request)
        variants = dict(get_picture_variants())
        variants.update(allowed_sizes_picture_variants(context))
        self.all_picture_variants = variants

    def __call__(self, data):
        result = super().__call__(data)
        if result is None:
            return None
        soup = BeautifulSoup(safe_text(result), "html.parser")
        for elem in soup.find_all("img"):
            for attr in ("data-picturevariant", "data-scale"):
                if attr in elem.attrs:
                    del elem.attrs[attr]
            classes = elem.attrs.get("class")
            if classes:
                kept = [
                    cls
                    for cls in classes
                    if not str(cls).startswith("picture-variant-")
                ]
                if kept:
                    elem.attrs["class"] = kept
                else:
                    del elem.attrs["class"]
        return str(soup)
