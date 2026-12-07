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
