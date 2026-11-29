/**
 * Unfold Extra - filer popup links
 *
 * Opens filer's popup links (New Folder, file and folder widget lookups) as
 * Django admin popup windows, ahead of Unfold's in-page related-object modal.
 */
'use strict';

(function () {
    if (window.unfoldExtraFilerPopupLinks) return;
    window.unfoldExtraFilerPopupLinks = true;

    const FILER_LINKS = [
        'a[data-filer-popup]',
        '.filer-widget a.related-lookup',
        '.filer-dropzone-folder a.related-lookup',
    ].join(', ');

    /** Runs Django's own click handler for a popup link: announce the click, then open the window. */
    function openPopup(link) {
        const isLookup = link.classList.contains('related-lookup');
        const jQuery = typeof django !== 'undefined' && django.jQuery;

        if (jQuery) {
            const name = isLookup ? 'django:lookup-related' : 'django:show-related';
            const announce = jQuery.Event(name, { href: link.href });

            jQuery(link).trigger(announce);
            if (announce.isDefaultPrevented()) return;
        }

        if (isLookup) {
            window.showRelatedObjectLookupPopup(link);
        } else {
            window.showRelatedObjectPopup(link);
        }
    }

    function handleClick(event) {
        const link = event.target.closest && event.target.closest(FILER_LINKS);

        if (!link || !link.href) return;

        event.preventDefault();
        // Also stops Django's delegated handler, which filer's base_site.html binds a second time.
        event.stopPropagation();
        openPopup(link);
    }

    /** Restates filer's inline-onclick "New Folder" button as an admin popup link. */
    function restateInlineLinks() {
        document.querySelectorAll('a[onclick*="showAddAnotherPopup"]').forEach(function (link) {
            link.removeAttribute('onclick');
            link.classList.add('related-widget-wrapper-link');
            link.dataset.popup = 'yes';
            link.dataset.filerPopup = '';

            // Django names the popup window after the link's id.
            if (!link.id) link.id = 'add_folder';
        });
    }

    window.addEventListener('click', handleClick, { capture: true });

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', restateInlineLinks);
    } else {
        restateInlineLinks();
    }
})();
