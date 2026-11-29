# -*- coding: utf-8 -*-
"""Regression tests for the captioned_image.pt JABOT override.

The stock plone.outputfilters caption template renders the caption with
``tal:content`` (text mode), which escapes a value that the filter has
already escaped with ``html_quote()``: a caption containing ``&quot;``
(quoted text in the stored ``data-captiontext`` attribute) ends up
double-escaped as ``&amp;quot;`` and visitors see the literal entity
text.  ``browser/overrides/plone.outputfilters.browser.captioned_image.pt``
renders the caption with ``structure`` instead, which is safe because
``html_quote()`` has escaped all user content and the only remaining
markup is the ``<br />`` inserted by ``newline_to_br()`` for line
breaks (which the stock template also showed as literal text).

Rendering goes through the real portal_transforms pipeline
(``RichTextValue.output_relative_to``, exactly what ``note_view.pt``
does).  z3c.jbot finds the current request via ``getSite().request``,
and production requests carry the theme layer (plone.browserlayer
marks them on traversal), so the test emulates that with
``alsoProvides`` and ``portal.request = request``.
"""

from html import unescape
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.textfield.value import RichTextValue
from plonetheme.kaerumy.interfaces import (  # noqa: E501
    IPlonethemeKaerumyLayer,
)
from plonetheme.kaerumy.testing import (  # noqa: E501
    PLONETHEME_KAERUMY_INTEGRATION_TESTING,
)
from zope.interface import alsoProvides

import re
import unittest


# What TinyMCE stores in the body: the caption lives in the
# data-captiontext attribute, where &quot; is correct escaping.
QUOTED_BODY = (
    '<p>Intro text.</p>\n'
    '<p><img src="/kaeru/notes/some-note/@@images/image" '
    'class="image-richtext image-inline captioned" '
    'data-picturevariant="large" data-scale="large" '
    'data-captiontext="placards reading &quot;Tangkap koruptor, '
    'bukan aktivis&quot; signs ( &quot;Arrest the corrupt, not '
    'activists&quot; )" /></p>'
)

# A caption with a line break; the filter turns it into <br /> markup.
MULTILINE_BODY = (
    '<p><img src="/kaeru/notes/some-note/@@images/image" '
    'class="image-richtext image-inline captioned" '
    'data-picturevariant="large" data-scale="large" '
    'data-captiontext="first line\nsecond line" /></p>'
)


class TestCaptionedImageOverride(unittest.TestCase):

    layer = PLONETHEME_KAERUMY_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.request = self.layer["request"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        # Make the theme layer visible to z3c.jbot for this request.
        alsoProvides(self.request, IPlonethemeKaerumyLayer)
        self.portal.request = self.request
        self.addCleanup(self._cleanup_portal_request)

    def _cleanup_portal_request(self):
        if getattr(self.portal, "request", None) is self.request:
            del self.portal.request

    def render(self, body):
        value = RichTextValue(
            raw=body,
            mimeType="text/html",
            outputMimeType="text/x-html-safe",
        )
        out = value.output_relative_to(self.portal)
        return out.decode("utf-8") if isinstance(out, bytes) else out

    def figcaption(self, out):
        match = re.search(
            r'<figcaption class="image-caption">(.*?)</figcaption>',
            out,
            re.S,
        )
        if match is None:
            self.fail("no figcaption rendered in: %r" % out[:2000])
        return match.group(1)

    def test_caption_with_quotes_is_not_double_escaped(self):
        out = self.render(QUOTED_BODY)
        self.assertIn("<figure", out)
        figcaption = self.figcaption(out)
        # The bug: the stock template escaped the already-escaped
        # caption a second time, so &quot; became &amp;quot; and
        # visitors saw the literal entity text.
        self.assertNotIn("&amp;quot;", figcaption)
        # The quotes must survive as real quotes (a single-escaped
        # &quot; would render identically in the browser and is also
        # acceptable).
        decoded = unescape(figcaption)
        self.assertIn('"Tangkap koruptor, bukan aktivis"', decoded)
        self.assertIn('"Arrest the corrupt, not activists"', decoded)

    def test_multiline_caption_linebreaks_are_markup(self):
        out = self.render(MULTILINE_BODY)
        figcaption = self.figcaption(out)
        # newline_to_br() inserts <br /> markup; the stock template
        # escaped it into literal text.
        self.assertIn("<br", figcaption)
        self.assertNotIn("&lt;br", figcaption)
        self.assertIn("first line", figcaption)
        self.assertIn("second line", figcaption)
