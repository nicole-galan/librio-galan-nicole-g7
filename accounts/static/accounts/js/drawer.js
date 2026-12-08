(function () {
    // Tell the stylesheet that JavaScript is available, so the sidebar is
    // only hidden off-screen when there is a button to open it.
    document.documentElement.classList.add('has-drawer');

    document.addEventListener('DOMContentLoaded', function () {
        var sidebar = document.querySelector('.dashboard-sidebar');
        if (!sidebar) return;

        sidebar.id = sidebar.id || 'app-sidebar';

        var toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.className = 'menu-toggle';
        toggle.setAttribute('aria-label', 'Open menu');
        toggle.setAttribute('aria-controls', sidebar.id);
        toggle.setAttribute('aria-expanded', 'false');
        toggle.innerHTML = '<span></span><span></span><span></span>';

        var backdrop = document.createElement('div');
        backdrop.className = 'drawer-backdrop';

        document.body.appendChild(toggle);
        document.body.appendChild(backdrop);

        var mq = window.matchMedia('(max-width: 900px)');

        function isOpen() {
            return document.body.classList.contains('drawer-open');
        }

        function setOpen(open) {
            document.body.classList.toggle('drawer-open', open);
            toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
            toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');

            if (open) {
                var firstLink = sidebar.querySelector('a, button');
                if (firstLink) firstLink.focus();
            } else {
                toggle.focus();
            }
        }

        toggle.addEventListener('click', function () { setOpen(!isOpen()); });
        backdrop.addEventListener('click', function () { setOpen(false); });

        // Close after choosing a page.
        sidebar.addEventListener('click', function (event) {
            if (event.target.closest('a')) {
                document.body.classList.remove('drawer-open');
                toggle.setAttribute('aria-expanded', 'false');
            }
        });

        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && isOpen()) setOpen(false);
        });

        // Going back to a wide screen always resets the drawer.
        function onChange() {
            if (!mq.matches) {
                document.body.classList.remove('drawer-open');
                toggle.setAttribute('aria-expanded', 'false');
            }
        }
        if (mq.addEventListener) mq.addEventListener('change', onChange);
        else mq.addListener(onChange);
    });
})();

// ---------------------------------------------------------------------
// MODALS: closing any modal reloads the page, so the screen always goes
// back to a clean, fresh state (no leftover search, errors or half-filled
// forms) and the app cannot get stuck in a broken half-open state.
// ---------------------------------------------------------------------
(function () {

    // Modals opened with a link (#bookModal, #addNoteModal, ...) are closed
    // by links that point to "#". Modals opened with JavaScript get the
    // "show" class and have their own close / cancel buttons.
    var JS_MODALS = '.admin-delete-modal, .password-modal-overlay';
    var JS_CLOSE_CONTROLS =
        '.admin-modal-close, .admin-modal-cancel-button, ' +
        '.password-modal-close, .password-cancel-button';

    // Load the current page again as a fresh GET request.
    // - Query values such as ?q=... or ?modal_open=1 are dropped, because
    //   they are what keep a modal open. Only the page number is kept, so
    //   the Admin stays on the same page of the user list.
    // - location.replace() is used instead of location.reload(), so a page
    //   that was shown after a form POST is never submitted a second time.
    window.librioReload = function () {
        var page = new URLSearchParams(window.location.search).get('page');
        var url = window.location.pathname + (page ? '?page=' + encodeURIComponent(page) : '');
        window.location.replace(url);
    };

    // Capture phase: runs before the page's own close handlers.
    document.addEventListener('click', function (event) {
        var target = event.target;
        if (!target || !target.closest) return;

        // Link-based modals: backdrop, X button and Cancel link.
        if (target.closest('.book-modal-overlay a[href="#"]')) {
            event.preventDefault();
            window.librioReload();
            return;
        }

        // JavaScript modals: X button and Cancel button.
        var control = target.closest(JS_CLOSE_CONTROLS);
        if (control && control.closest(JS_MODALS)) {
            window.librioReload();
            return;
        }

        // JavaScript modals: click on the dark area around the card.
        if (target.matches(JS_MODALS) && target.classList.contains('show')) {
            window.librioReload();
        }
    }, true);

    // Escape closes whichever modal is open.
    document.addEventListener('keydown', function (event) {
        if (event.key !== 'Escape') return;

        var openModal = document.querySelector(
            '.book-modal-overlay:target, .admin-delete-modal.show, .password-modal-overlay.show'
        );

        if (openModal) window.librioReload();
    }, true);

})();
