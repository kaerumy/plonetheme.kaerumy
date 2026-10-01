# -*- coding: utf-8 -*-
"""Picture variants derived from the allowed image sizes.

Plone 6's TinyMCE "insert image" dialog lists the sizes from the
``plone.picture_variants`` registry record (three stock variants: Large,
Medium, Small) instead of the allowed sizes configured in the Image
Handling Settings (``plone.allowed_sizes``).

:func:`allowed_sizes_picture_variants` derives one picture variant per
allowed size so the editor offers exactly the configured sizes. The result
mirrors the shape of the ``plone.picture_variants`` registry record so both
the TinyMCE dialog and the ``plone.outputfilters`` ``picture_variants``
filter can consume it.
"""

from plone.namedfile.interfaces import IAvailableSizes
from zope.component import getUtility
from zope.component import queryUtility
from zope.i18n import translate
from zope.schema.interfaces import IVocabularyFactory


SCALES_VOCABULARY = "plone.app.vocabularies.ImagesScales"


def allowed_sizes_picture_variants(context=None):
    """Return one picture variant per size in ``plone.allowed_sizes``.

    Variant keys and order follow the sizes as configured in the Image
    Handling Settings. Titles are the (translated) scale labels of the
    stock ``plone.app.vocabularies.ImagesScales`` vocabulary.

    The srcset of a variant covers the selected size and all smaller
    ones, so the selected size acts as the maximum rendered width.
    """
    sizes_util = queryUtility(IAvailableSizes)
    if sizes_util is None:
        return {}
    sizes = sizes_util()
    if not sizes:
        return {}
    factory = getUtility(IVocabularyFactory, SCALES_VOCABULARY)
    vocabulary = factory(context)
    titles = {term.value: translate(term.title) for term in vocabulary}
    widths = {scale: width for scale, (width, height) in sizes.items()}
    variants = {}
    for scale, (width, height) in sizes.items():
        sourceset = {"scale": scale}
        smaller = [s for s in sizes if widths[s] < width]
        if smaller:
            sourceset["additionalScales"] = smaller
        variants[scale] = {
            "title": titles.get(scale, scale),
            "sourceset": [sourceset],
        }
    return variants
