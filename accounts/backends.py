from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailOrUsernameBackend(ModelBackend):
    """Let people sign in with either their username or their email address.

    The login form is labelled "Username or Email", so both must work.
    Usernames are matched exactly (as before); emails are matched ignoring
    case, because registration stores emails in lower case.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()

        if username is None:
            username = kwargs.get(User.USERNAME_FIELD)

        if not username or password is None:
            return None

        identifier = username.strip()

        user = User.objects.filter(username=identifier).first()

        if user is None and '@' in identifier:
            user = User.objects.filter(email__iexact=identifier).first()

        if user is None:
            # Hash a dummy password so a missing account takes as long as a wrong password.
            User().set_password(password)
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user

        return None
