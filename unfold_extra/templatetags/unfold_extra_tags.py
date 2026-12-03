from __future__ import annotations

import re
from functools import lru_cache
from typing import Any, Mapping

from django import template
from django.conf import settings
from django.templatetags.static import static
from django.utils.safestring import mark_safe

register = template.Library()

# accept any CSS color function; pass-through unchanged
_FUNC_PREFIXES = ("oklch(", "lab(", "lch(", "rgb(", "rgba(", "hsl(", "hsla(", "color(", "var(")
_RGB_COMMA = re.compile(r"^\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*$")
_RGB_SPACE = re.compile(r"^\s*\d{1,3}\s+\d{1,3}\s+\d{1,3}\s*$")

def _to_css_value(v) -> str:
    s = str(v).strip()
    if s.startswith(_FUNC_PREFIXES) or s.startswith("#"):  # color function or hex → already valid
        return s
    # legacy palettes like "249, 250, 251" or "249 250 251"
    if _RGB_COMMA.match(s):
        return f"rgb({s})"
    if _RGB_SPACE.match(s):
        r, g, b = re.split(r"\s+", s)
        return f"rgb({r}, {g}, {b})"
    return s  # named colors etc.

@register.simple_tag
def unfold_theme_colors() -> str:
    """
    Emit the same custom properties Unfold injects in admin, but for the frontend.
    Uses Unfold's get_config() to resolve colors (includes defaults).
    Works with OKLCH palettes (preferred) or older rgb triplets.
    """
    try:
        from unfold.settings import get_config
        colors = get_config().get("COLORS") or {}
    except ImportError:
        colors = (getattr(settings, "UNFOLD", {}) or {}).get("COLORS") or {}

    if not colors:
        return ""

    out = ['<style id="unfold-theme-colors">', ":root {"]
    for group, mapping in colors.items():
        if not isinstance(mapping, dict):
            continue
        if group == "font":
            for name, val in mapping.items():
                out.append(f"  --color-font-{name}: {_to_css_value(val)};")
            continue
        # base/primary/... with numeric shades
        try:
            items = sorted(mapping.items(), key=lambda kv: int(kv[0]))
        except Exception:
            items = mapping.items()
        for shade, val in items:
            out.append(f"  --color-{group}-{shade}: {_to_css_value(val)};")
    out += ["}", "</style>"]
    return mark_safe("\n".join(out))

@register.simple_tag(takes_context=True)
def unfold_extra_styles(context) -> str:
    """
    Load Unfolds extra stylesheet and adds theme colors from settings.UNFOLD['COLORS'].
    """
    if not (context.get("user") and context["user"].is_authenticated):
        return ""

    link_tag = f'<link rel="stylesheet" type="text/css" href="{static("unfold_extra/css/styles.css")}">'
    theme_style = unfold_theme_colors()
    html = f"{link_tag}\n{theme_style}" if theme_style else link_tag
    return mark_safe(html)

@register.simple_tag
def unfold_cms_header_add_button() -> bool:
    """Return the ``UNFOLD_CMS_HEADER_ADD_BUTTON`` setting (default ``True``).

    When *True* the CMS "New Page" button is rendered in Unfold's standard
    header position instead of inside the pagetree body.
    """
    return getattr(settings, "UNFOLD_CMS_HEADER_ADD_BUTTON", True)


@register.simple_tag(takes_context=True)
def unfold_action_classes(context) -> str:
    """CSS classes for a default-variant Unfold action ``<li>``.

    Thin wrapper over Unfold's ``action_item_classes`` for the case where we
    don't have an ``UnfoldAction`` instance (e.g. upstream templates that emit
    bare ``<li>`` items into the nav-actions list). The underlying tag needs
    a dict-like ``action`` argument and Django template syntax can't express a
    literal empty dict, so calling from Python sidesteps that.
    """
    from unfold.templatetags.unfold import action_item_classes
    return action_item_classes(context, {})


@register.simple_tag(takes_context=True)
def unfold_extra_theme_sync(context) -> str:
    """
    Load a custom theme receiver script to switch django cm theme from unfolding when encapsulated in an iframe.
    """
    if not (context.get("user") and context["user"].is_authenticated):
        return ""

    src = static("unfold_extra/js/theme-sync.js")
    return mark_safe(f'<script src="{src}"></script>')

@lru_cache(maxsize=1)
def _versioning_admin_js_path() -> str:
    """
    djangocms-versioning 2.7 consolidated ``js/object-tools.js`` (and related)
    into ``js/admin/versioning.js``. Resolve by file presence.
    """
    from pathlib import Path

    import djangocms_versioning

    js_dir = Path(djangocms_versioning.__file__).parent / "static" / "djangocms_versioning" / "js"
    if (js_dir / "admin" / "versioning.js").is_file():
        return "djangocms_versioning/js/admin/versioning.js"
    return "djangocms_versioning/js/object-tools.js"


@register.simple_tag
def djangocms_versioning_admin_js() -> str:
    """Static URL of the versioning admin JS shipped by the installed djangocms-versioning."""
    return static(_versioning_admin_js_path())


@register.filter
def unfold_file_widget(bound_field):
    """Render a plain ``FileInput`` field with Unfold's file widget.

    Views that build their own form (djangocms-transfer's import) never pass it through
    Unfold, so the browser's native file control would show up unstyled.
    """
    from django import forms
    from unfold.widgets import UnfoldAdminFileFieldWidget

    widget = bound_field.field.widget
    if type(widget) is forms.FileInput:
        bound_field.field.widget = UnfoldAdminFileFieldWidget(attrs=dict(widget.attrs))
    return bound_field
