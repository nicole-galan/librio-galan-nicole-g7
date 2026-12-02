from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import User


def reader_required(view_func):
    """Allow only logged-in accounts that have the Reader role.

    SECURITY: the role is checked here, inside the view layer, so hiding a
    button in a template is never the only protection.
    - Visitors who are not logged in are sent to the login page.
    - Logged-in accounts that are not Readers (e.g. the Admin) get the 403 page.
    """

    @login_required
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role != User.Role.READER:
            raise PermissionDenied('Only Reader accounts can use the bookshelf.')

        return view_func(request, *args, **kwargs)

    return _wrapped_view
