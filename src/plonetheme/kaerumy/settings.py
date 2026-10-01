# -*- coding: utf-8 -*-
"""Patterns settings with the TinyMCE image sizes taken from the allowed
image sizes (Image Handling Settings) instead of the stock
``plone.picture_variants`` registry record.
"""

from .image_sizes import allowed_sizes_picture_variants
from Products.CMFPlone.patterns.settings import (
    PatternSettingsAdapter as StockPatternSettingsAdapter,
)


class PatternSettingsAdapter(StockPatternSettingsAdapter):
    """``plone.base.interfaces.IPatternsSettings`` adapter.

    Shadows the stock adapter (it is registered under the same names for
    the theme browser layer): the ``picture_variants`` used by the TinyMCE
    "insert image" dialog are derived from ``plone.allowed_sizes``, so the
    editor offers exactly the sizes configured in the Image Handling
    Settings.
    """

    @property
    def picture_variants(self):
        return allowed_sizes_picture_variants(self.context)
