# -*- coding: utf-8 -*-
"""Tests for the plone.picture_variants registry record.

The TinyMCE "insert image" dialog and the stock plone.outputfilters
"picture_variants" filter both read this record, so offering the site's
image sizes in the editor dialog is pure configuration (see
profiles/default/registry/picture_variants.xml).
"""

from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.base.interfaces import IPatternsSettings
from plone.outputfilters.filters.picture_variants import PictureVariantsFilter
from plone.registry.interfaces import IRegistry
from plonetheme.kaerumy.testing import (  # noqa: E501
    PLONETHEME_KAERUMY_INTEGRATION_TESTING,
)
from zope.component import getMultiAdapter
from zope.component import getUtility

import unittest


# The site's Image Handling allowed sizes (plone.allowed_sizes).
SIZES = [
    "4k 2160:2160",
    "huge 1600:65536",
    "great 1200:65536",
    "larger 1000:65536",
    "large 768:768",
    "teaser 600:65536",
    "preview 400:400",
    "mini 200:200",
    "thumb 128:128",
    "tile 64:64",
    "icon 32:32",
    "listing 16:16",
]

EXPECTED_KEYS = [
    "4k",
    "huge",
    "great",
    "larger",
    "large",
    "teaser",
    "preview",
    "mini",
    "thumb",
]


class TestPictureVariantsRecord(unittest.TestCase):

    layer = PLONETHEME_KAERUMY_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.registry = getUtility(IRegistry)
        original = self.registry.get("plone.allowed_sizes")
        self.addCleanup(self.registry.__setitem__, "plone.allowed_sizes", original)
        self.registry["plone.allowed_sizes"] = SIZES

    def test_profile_sets_picture_variants(self):
        variants = self.registry["plone.picture_variants"]
        self.assertEqual(list(variants), EXPECTED_KEYS)
        for key in EXPECTED_KEYS:
            self.assertEqual(variants[key]["sourceset"], [{"scale": key}])
            self.assertIn(key, variants[key]["title"].lower())

    def test_stock_settings_adapter_offers_the_sizes(self):
        # The stock adapter (no layer shadowing anymore) exposes the record
        # to the TinyMCE "pictureVariants" config.
        adapter = getMultiAdapter(
            (self.portal, self.request, None),
            IPatternsSettings,
            name="pattern_settings",
        )
        self.assertEqual(list(adapter.picture_variants), EXPECTED_KEYS)

    def test_stock_filter_converts_inserted_images(self):
        filter_ = PictureVariantsFilter(self.portal, self.request)
        html = (
            '<img src="/kaeru/notes/some-note/@@images/image" '
            'class="image-richtext picture-variant-large" '
            'data-picturevariant="large" data-scale="large" />'
        )
        result = filter_(html)
        self.assertIn("<picture>", result)
        self.assertIn('/kaeru/notes/some-note/@@images/image/large"', result)
        # the srcset is auto-completed from the allowed sizes
        self.assertIn("/kaeru/notes/some-note/@@images/image/huge 1600w", result)
        self.assertIn("/kaeru/notes/some-note/@@images/image/4k 2160w", result)
        self.assertIn("/kaeru/notes/some-note/@@images/image/preview 400w", result)
        self.assertIn("/kaeru/notes/some-note/@@images/image/thumb 128w", result)
