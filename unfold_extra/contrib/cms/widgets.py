from cms.forms.utils import get_page_choices, get_site_choices
from cms.forms.widgets import PageSelectWidget
from django import forms
from djangocms_link.fields import LinkWidget
from unfold.widgets import UnfoldAdminSelectWidget, UnfoldAdminTextInputWidget


class UnfoldPageSelectWidget(PageSelectWidget):
    """PageSelectWidget with Unfold-styled selects in a stacked layout."""

    template_name = "unfold_extra/cms/widgets/pageselectwidget.html"

    def _build_widgets(self):
        site_choices = get_site_choices()
        page_choices = get_page_choices()
        self.site_choices = site_choices
        self.choices = page_choices
        self.widgets = (
            UnfoldAdminSelectWidget(choices=site_choices),
            UnfoldAdminSelectWidget(choices=[("", "----")]),
            UnfoldAdminSelectWidget(choices=self.choices),
        )


class UnfoldPageSelectInlineWidget(UnfoldPageSelectWidget):
    """Inline-safe variant: patches the ``__prefix__`` bug in cloned rows."""

    class Media:
        js = ("unfold_extra/cms/js/pageselect_inline.js",)


class UnfoldLinkWidget(LinkWidget):
    """djangocms-link's LinkWidget with Unfold-styled type dropdown and text inputs.

    Autocomplete and file sub-widgets stay as they are: the link JS depends on them.
    """

    def __init__(self, site_selector: bool | None = None):
        super().__init__(site_selector)
        self.widgets = [self._restyle(widget) for widget in self.widgets]

    @staticmethod
    def _restyle(widget: forms.Widget) -> forms.Widget:
        if type(widget) is forms.Select:
            return UnfoldAdminSelectWidget(attrs=dict(widget.attrs), choices=widget.choices)
        if type(widget) in (forms.TextInput, forms.URLInput):
            return UnfoldAdminTextInputWidget(attrs=dict(widget.attrs))
        return widget
