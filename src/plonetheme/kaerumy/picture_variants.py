# -*- coding: utf-8 -*-
"""Self-heal for the ``plone.picture_variants`` registry record.

The theme's default profile sets this record (see
profiles/default/registry/picture_variants.xml) so that the TinyMCE
"insert image" dialog and the plone.outputfilters picture_variants
filter offer the site's image sizes instead of the stock
Large/Medium/Small.

The record, however, belongs to the core IImagingSchema interface:
the core ``plone:dependencies`` profile re-imports that whole
interface with its schema defaults.  Whenever a core profile is fully
imported on the site again (site rebuild, a GenericSetup import with
the "reapply" dependency strategy, or a core upgrade that re-imports
registry records), the record is silently reverted to the stock
Large/Medium/Small and the editor's size list collapses with it.

This guard (registered as an IBeforeTraverseEvent subscriber in
configure.zcml, fired by CMFCore's PortalObject on every site
publish) restores the theme's value from the profile file whenever
the record holds the core default (or an explicit None).  A
deliberately customised value -- anything different from the core
default -- is left alone.  A record that has been removed from the
registry entirely is left alone as well: registering records at
runtime is a GenericSetup operation, and a profile import (the only
realistic way the record gets clobbered) always leaves it registered.

The check is a couple of dict lookups per request, and a write only
happens on the first request after a revert, so the steady-state cost
is negligible.

Note that the subscriber is global to the Zope instance, not to a
single site: on an instance hosting more than one site, the guard
will normalise the record on every site.  This is acceptable for the
sites this instance serves (all themed with plonetheme.kaerumy); on a
stock-only site the effect is cosmetic at worst (the size list shows
the site's size names; scales missing from that site's
plone.allowed_sizes are simply skipped by the picture_variants
filter).
"""

import json
import os
import xml.etree.ElementTree as ET

from plone.base.interfaces.controlpanel import IImagingSchema
from plone.registry.interfaces import IRegistry
from zope.component import getUtility


#: The name of the registry record this guard protects.
RECORD = "plone.picture_variants"

#: The stock value a core profile import writes (the schema default of
#: the installed plone.base, so this always tracks the running stack).
STOCK_DEFAULT = IImagingSchema["picture_variants"].default

#: The theme's value, parsed from the profile file (the single source
#: of truth, same file the default profile installs) and cached.
THEME_VARIANTS = None


def theme_picture_variants():
    """Return the picture variants configuration of the default profile."""
    global THEME_VARIANTS
    if THEME_VARIANTS is None:
        path = os.path.join(
            os.path.dirname(__file__),
            "profiles", "default", "registry", "picture_variants.xml",
        )
        with open(path) as f:
            root = ET.parse(f).getroot()
        THEME_VARIANTS = json.loads(root.findtext("record/value"))
    return THEME_VARIANTS


def guard_picture_variants(context, event):
    """Restore the theme's picture variants if a core profile import
    reverted the record to the stock default (or an explicit None).

    Runs on every site publish; see the module docstring for why and
    for the (deliberately) narrow set of states it changes.
    """
    registry = getUtility(IRegistry)
    current = registry.get(RECORD)
    if isinstance(current, str):
        # JSON values are stored as Python objects; tolerate a raw
        # JSON string defensively, but never crash on broken content.
        try:
            current = json.loads(current)
        except ValueError:
            return
    if current is not None and current != STOCK_DEFAULT:
        # A deliberately customised value -- leave it alone.
        return
    if RECORD not in registry.records:
        # Not registered at all: nothing to restore (see module
        # docstring).
        return
    registry[RECORD] = theme_picture_variants()
