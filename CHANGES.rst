Changelog
=========


1.0a1 (unreleased)
------------------

- Guard the ``plone.picture_variants`` registry record against core
  profile imports: the record (which the default profile sets to the
  site's image sizes for the TinyMCE "insert image" dialog and the
  picture_variants output filter) belongs to the core IImagingSchema
  interface, which the core ``plone:dependencies`` profile re-imports
  with its schema defaults.  A core profile re-import on the site
  (rebuild, GenericSetup import with the "reapply" dependency
  strategy, core upgrade) therefore silently reverted the record and
  the editor's size list collapsed to the stock Large/Medium/Small.
  An IBeforeTraverseEvent subscriber (picture_variants.py) now
  restores the theme's value from the profile file whenever the
  record is equal to the core default (or explicitly None); a
  customised value is left alone.

- Fix image captions in note bodies double-escaping their quotes: the
  stock ``plone.outputfilters`` caption template rendered the caption
  with ``tal:content`` (text mode) although the filter had already
  escaped it with ``html_quote()``, so a ``&quot;`` (a quote in the
  stored ``data-captiontext`` attribute) showed up in the caption as
  literal ``&quot;`` text (``&amp;quot;`` in the HTML source) and line
  breaks as literal ``<br />`` text. Add a JABOT override that renders
  the caption with ``structure`` instead
  (``browser/overrides/plone.outputfilters.browser.captioned_image.pt``):
  safe, because ``html_quote()`` escapes all user content and the only
  remaining markup is the deliberate ``<br />`` inserted by
  ``newline_to_br()``. The fix is at render time, so existing notes are
  healed without a data migration.
  [kaerumy]

- Make the TinyMCE "insert image" dialog's Size options match the
  image sizes of this site instead of the stock
  ``plone.picture_variants`` record (fixed Large/Medium/Small). Both
  the dialog and the stock ``plone.outputfilters`` picture_variants
  filter read that same record, so it is set from the default profile
  (profiles/default/registry/picture_variants.xml) with one variant
  per image size; the chosen size acts as the maximum rendered width
  and the ``<source>`` srcset is auto-completed from
  ``plone.allowed_sizes`` (Image Handling Settings,
  /@@imaging-controlpanel) by plone.namedfile. Kept in sync with the
  allowed sizes, which are only changed rarely.
  [kaerumy]

- Remove the duplicated RSS feed (document actions) link: Plone 6's
  #content article already contains the below-content viewlets in its
  own footer, so the extra ``#viewlet-below-content`` copy in the theme's
  central column (rules.xml) rendered the RSS feed link twice. Center
  the remaining actions list in css/plone6.css.
  [kaerumy]

- Complete the port of the P5 site's custom.css in css/plone6.css: hide
  the latest-note collection heading (not just the byline) for anonymous
  visitors, and apply the P5 item title (sohne stack, 48px, no
  underline) and item description (sohne stack, 22px, grey) styling to
  the Plone 6 full-view markup (h1 > a.summary.url, .item p.lead).
  [kaerumy]

- Fix TinyMCE "Insert image" (and link) dialog: the theme's Bootstrap 3
  (`.fade { opacity: 0 }`, `.modal.fade .modal-dialog` transform/margins)
  overrode the Bootstrap 5 rules of Plone 6's plone-modal pattern, so the
  dialog was invisible or mispositioned. Re-assert the Bootstrap 5
  behaviour in css/plone6.css.
  [kaerumy]

- Keep Plone 6 modals within the viewport (`.modal-dialog` max-height,
  scrolling `.modal-body`) and compact the TinyMCE image dialog's
  selected-items list (auto-width chips, 40px thumbnail, single-line
  title, no path), which previously grew taller than the dialog.
  [kaerumy]

- Fix the theme manifest's ``tinymce-content-css`` value: it lacked the
  leading slash (barceloneta uses ``/++theme++...``), so CMFPlone's URL
  concatenation produced ``{portal}++theme++.../css/main.css`` (missing
  slash) and the TinyMCE content iframe got a 404 instead of the theme
  CSS.
  [kaerumy]

- Remove the ``plone.custom_plugins`` TinyMCE registry record, which
  registered the ``template`` plugin from the Plone 5 static path
  (``++plone++static/components/tinymce-builded/...``). That path no
  longer exists in Plone 6 (plugins are pre-bundled in
  plone.staticresources), so every editor load produced a 404 console
  error. Note: the template plugin is not part of the Plone 6 bundle,
  so the ``plone.templates`` list has no effect on Plone 6 either.
  [kaerumy]

- Initial release.
  [kaerumy]
