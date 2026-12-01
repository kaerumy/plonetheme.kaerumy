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
from plone.base.interfaces.controlpanel import IImagingSchema
from plone.outputfilters.filters.picture_variants import PictureVariantsFilter
from plone.registry.interfaces import IRegistry
from plonetheme.kaerumy import picture_variants
from plonetheme.kaerumy.testing import (  # noqa: E501
    PLONETHEME_KAERUMY_INTEGRATION_TESTING,
)
from zope.component import getMultiAdapter
from zope.component import getUtility
from zope.event import notify
from zope.traversing.interfaces import BeforeTraverseEvent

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


class _RegistryStub:
    """Mimics the plone.registry API surface the guard uses
    (``get``, ``records.__contains__`` and ``__setitem__``)."""

    def __init__(self, mapping):
        self.mapping = mapping
        self.records = self

    def get(self, name, default=None):
        return self.mapping.get(name, default)

    def __contains__(self, name):
        return name in self.mapping

    def __setitem__(self, name, value):
        if name not in self.mapping:
            # like the real registry: you cannot set a value for a
            # record that is not registered
            raise KeyError(name)
        self.mapping[name] = value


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

    # The record is owned by the core IImagingSchema interface, so a
    # core profile import re-imports it with the schema default
    # (stock Large/Medium/Small) and silently reverts the editor's
    # size list.  The guard in picture_variants.py restores the
    # theme's value on traversal.

    def _restore_record(self):
        original = self.registry.get("plone.picture_variants")
        self.addCleanup(
            self.registry.__setitem__, "plone.picture_variants", original)

    def _clobber_with_stock_default(self):
        self.registry["plone.picture_variants"] = IImagingSchema[
            "picture_variants"].default

    def test_guard_restores_stock_default(self):
        self._restore_record()
        self._clobber_with_stock_default()
        picture_variants.guard_picture_variants(
            self.portal, BeforeTraverseEvent(self.portal, self.request))
        self.assertEqual(
            list(self.registry["plone.picture_variants"]), EXPECTED_KEYS)

    def test_guard_restores_missing_record(self):
        # The record only "is missing" if it was never registered;
        # exercise that branch with a stub registry (the guard must
        # neither raise nor fabricate a registration).
        original = picture_variants.getUtility
        stub = _RegistryStub({})
        picture_variants.getUtility = lambda interface: stub
        self.addCleanup(setattr, picture_variants, "getUtility", original)
        picture_variants.guard_picture_variants(
            self.portal, BeforeTraverseEvent(self.portal, self.request))
        self.assertEqual(stub.mapping, {})

    def test_guard_restores_none_value(self):
        # Registered but explicitly empty: restore as well.
        self._restore_record()
        self.registry["plone.picture_variants"] = None
        picture_variants.guard_picture_variants(
            self.portal, BeforeTraverseEvent(self.portal, self.request))
        self.assertEqual(
            list(self.registry["plone.picture_variants"]), EXPECTED_KEYS)

    def test_guard_leaves_custom_value_alone(self):
        # A deliberately customised value must not be reverted.
        self._restore_record()
        custom = {
            "custom": {
                "title": "Custom",
                "sourceset": [{"scale": "large"}],
            },
        }
        self.registry["plone.picture_variants"] = custom
        picture_variants.guard_picture_variants(
            self.portal, BeforeTraverseEvent(self.portal, self.request))
        self.assertEqual(self.registry["plone.picture_variants"], custom)

    def test_guard_subscriber_is_registered(self):
        # The guard is registered for IBeforeTraverseEvent in
        # configure.zcml; firing the event (as traversal does) must
        # run it.
        self._restore_record()
        self._clobber_with_stock_default()
        notify(BeforeTraverseEvent(self.portal, self.request))
        self.assertEqual(
            list(self.registry["plone.picture_variants"]), EXPECTED_KEYS)
