# -*- coding: utf-8 -*-
"""Tests for the TinyMCE image sizes derived from the allowed image sizes."""

from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.base.interfaces import IPatternsSettings
from plone.outputfilters.interfaces import IFilter
from plone.registry.interfaces import IRegistry
from plonetheme.kaerumy.filters import AllowedSizesPictureVariantsFilter
from plonetheme.kaerumy.image_sizes import allowed_sizes_picture_variants
from plonetheme.kaerumy.settings import PatternSettingsAdapter
from plonetheme.kaerumy.testing import (  # noqa: E501
    PLONETHEME_KAERUMY_INTEGRATION_TESTING,
)
from zope.component import getAdapters
from zope.component import getMultiAdapter
from zope.component import getUtility

import unittest


SIZES = [
    "large 768:768",
    "preview 400:400",
    "thumb 128:128",
]


class TestAllowedSizesPictureVariants(unittest.TestCase):
    layer = PLONETHEME_KAERUMY_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.registry = getUtility(IRegistry)
        original = self.registry.get("plone.allowed_sizes")
        self.addCleanup(self.registry.__setitem__, "plone.allowed_sizes", original)
        self.registry["plone.allowed_sizes"] = SIZES

    def test_variants_follow_allowed_sizes(self):
        variants = allowed_sizes_picture_variants(self.portal)
        self.assertEqual(list(variants), ["large", "preview", "thumb"])
        for size in SIZES:
            name = size.split()[0]
            self.assertEqual(variants[name]["sourceset"][0]["scale"], name)
            self.assertIn(name, variants[name]["title"])

    def test_variant_srcset_is_capped_at_selected_size(self):
        variants = allowed_sizes_picture_variants(self.portal)
        self.assertEqual(
            variants["large"]["sourceset"][0].get("additionalScales"),
            ["preview", "thumb"],
        )
        self.assertNotIn("additionalScales", variants["thumb"]["sourceset"][0])

    def test_settings_adapter_picture_variants(self):
        adapter = PatternSettingsAdapter(self.portal, self.request, None)
        self.assertEqual(list(adapter.picture_variants), ["large", "preview", "thumb"])

    def test_settings_adapter_registered_for_layer(self):
        # The integration test request conforms to the theme layer, so the
        # layer-scoped adapter shadows the stock one.
        adapter = getMultiAdapter(
            (self.portal, self.request, None),
            IPatternsSettings,
            name="pattern_settings",
        )
        self.assertIsInstance(adapter, PatternSettingsAdapter)

    def test_filter_registered_for_layer(self):
        results = getAdapters((self.portal, self.request), IFilter)
        filters = [f for _, f in results]
        self.assertEqual(
            len(
                [f for f in filters if isinstance(f, AllowedSizesPictureVariantsFilter)]
            ),
            1,
        )

    def test_filter_understands_allowed_sizes(self):
        filter_ = AllowedSizesPictureVariantsFilter(self.portal, self.request)
        self.assertEqual(
            filter_.all_picture_variants["large"]["sourceset"],
            [{"scale": "large", "additionalScales": ["preview", "thumb"]}],
        )
        html = (
            '<img src="/@@images/image" '
            'class="image-richtext picture-variant-large" '
            'data-picturevariant="large" data-scale="large" />'
        )
        result = filter_(html)
        self.assertIn("<picture>", result)
        self.assertIn("/@@images/image/large", result)
        self.assertIn("768w", result)
        # smaller sizes are offered in the srcset, larger ones are not
        self.assertIn("/@@images/image/preview", result)
        self.assertNotIn("/@@images/image/4k", result)
        # the variant attributes are cleared so the stock filter (which
        # runs afterwards) does not convert the image a second time
        self.assertNotIn("data-picturevariant", result)
        self.assertNotIn("picture-variant-", result)

    def test_filter_keeps_registry_variants(self):
        filter_ = AllowedSizesPictureVariantsFilter(self.portal, self.request)
        self.assertIn("medium", filter_.all_picture_variants)
