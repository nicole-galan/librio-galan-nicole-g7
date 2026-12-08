from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie

from books.services import search_google_books
from books.models import Book, Note

from .decorators import reader_required
from .forms import UserRegistrationForm, UserProfileForm
from .models import User

MAX_SEARCH_LENGTH = 100
USERS_PER_PAGE = 10


def parse_user_id(raw_value):
    # SECURITY: an invalid ID (e.g. "abc") must never crash the page.
    try:
        return int(raw_value)
    except (TypeError, ValueError):
        return None


def is_designated_admin(account):
    # SECURITY: the one protected Admin account.
    return account.username == 'admin' and account.email == 'admin.librio@gmail.com'


def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, 'Your account has been created successfully!')
            return redirect('login')

    else:
        form = UserRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


@ensure_csrf_cookie
def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            # ISS-04: Confirm to the user that sign-in was successful.
            messages.success(
                request,
                f'Welcome back, {user.username}! You have signed in successfully.'
            )

            # BUSINESS LOGIC: Only the designated Admin account enters Admin Dashboard.
            if (
                user.username == 'admin'
                and user.email == 'admin.librio@gmail.com'
            ):
                return redirect('admin_dashboard')

            return redirect('reader_dashboard')

    else:
        form = AuthenticationForm()

    return render(request, 'accounts/login.html', {'form': form})


@reader_required
def reader_dashboard(request):
    # BUSINESS LOGIC: Only load books belonging to the logged-in Reader.
    books = Book.objects.filter(user=request.user).order_by('-created_at')

    # BUSINESS LOGIC: Count the whole shelf so "empty shelf" and "no match" differ.
    shelf_total = books.count()

    # BUSINESS LOGIC: Filter the Reader's own shelf using "?shelf_q=" (title or author).
    shelf_query = request.GET.get('shelf_q', '').strip()[:MAX_SEARCH_LENGTH]

    if shelf_query:
        # Every word must appear in the title or the author (any order).
        for word in shelf_query.split():
            books = books.filter(
                Q(title__icontains=word) | Q(author__icontains=word)
            )

    # BUSINESS LOGIC: Open the add-book modal using the "?q=" URL parameter.
    modal_open = 'q' in request.GET
    query = request.GET.get('q', '').strip()
    results = []
    search_error = None

    # VALIDATION: reject a search that is too long before calling the API.
    if len(query) > MAX_SEARCH_LENGTH:
        search_error = f'Please keep your search to {MAX_SEARCH_LENGTH} characters or fewer.'
        query = query[:MAX_SEARCH_LENGTH]

    elif query:
        try:
            # BUSINESS LOGIC: Search Google Books using the Reader's query.
            results = search_google_books(query)

            # BUSINESS LOGIC: Mark books the Reader has already saved.
            saved_ids = set(
                books.exclude(google_book_id='').values_list(
                    'google_book_id', flat=True
                )
            )

            for book in results:
                book['saved'] = book['google_book_id'] in saved_ids

        except Exception as e:
            search_error = str(e)

    return render(request, 'accounts/reader_dashboard.html', {
        'books': books,
        'shelf_total': shelf_total,
        'shelf_query': shelf_query,
        'modal_open': modal_open,
        'query': query,
        'results': results,
        'search_error': search_error,
    })


@login_required
def admin_dashboard(request):

    # BUSINESS LOGIC: Only the designated Admin account can access this dashboard.
    if (
        request.user.username != 'admin'
        or request.user.email != 'admin.librio@gmail.com'
    ):
        raise PermissionDenied('You are not allowed to access this page.')

    # BUSINESS LOGIC: Filter the user table using "?user_q=" (username or email).
    user_query = request.GET.get('user_q', '').strip()[:MAX_SEARCH_LENGTH]

    all_users = User.objects.order_by('-date_joined', '-pk')

    if user_query:
        all_users = all_users.filter(
            Q(username__icontains=user_query) | Q(email__icontains=user_query)
        )

    # BUSINESS LOGIC: Prepare dashboard data for display.
    def get_dashboard_context():

        return {
            'user_query': user_query,
            'total_users': User.objects.count(),
            'total_readers': User.objects.filter(role=User.Role.READER).count(),
            'total_books': Book.objects.count(),
            'total_notes': Note.objects.count(),

            # BUSINESS LOGIC: Display every registered account, newest first,
            # split into pages so the table stays readable.
            'users_page': Paginator(
                all_users, USERS_PER_PAGE
            ).get_page(request.GET.get('page')),

            # BUSINESS LOGIC: Display the newest books across the system.
            'recent_books': Book.objects.select_related('user').order_by('-created_at')[:5],
        }

    # BUSINESS LOGIC: Handle Admin's delete-user request.
    if request.method == 'POST' and request.POST.get('action') == 'delete_user':

        raw_user_id = request.POST.get('delete_user_id', '')
        target_user_id = parse_user_id(raw_user_id)
        admin_password = request.POST.get('admin_password', '')

        # BUSINESS LOGIC: Verify Admin's password before allowing deletion.
        if not request.user.check_password(admin_password):

            context = get_dashboard_context()
            context.update({
                'delete_modal_open': True,
                'delete_error': 'Incorrect Admin password. Please try again.',
                'delete_user_id': raw_user_id,
            })

            # BUSINESS LOGIC: Retrieve the username for the confirmation modal.
            target_user = (
                User.objects.filter(pk=target_user_id).first()
                if target_user_id is not None else None
            )

            if target_user:
                context['delete_username'] = target_user.username

            return render(request, 'accounts/admin_dashboard.html', context)

        # BUSINESS LOGIC: Find the account selected for deletion.
        target_user = (
            User.objects.filter(pk=target_user_id).first()
            if target_user_id is not None else None
        )

        if not target_user:
            messages.error(request, 'The selected user no longer exists.')
            return redirect('admin_dashboard')

        # BUSINESS LOGIC: Protect the designated Admin account.
        if (
            target_user.username == 'admin'
            and target_user.email == 'admin.librio@gmail.com'
        ):
            messages.error(request, 'The Admin account cannot be deleted.')
            return redirect('admin_dashboard')

        # BUSINESS LOGIC: Prevent Admin from deleting their own account.
        if target_user.pk == request.user.pk:
            messages.error(request, 'You cannot delete your own account.')
            return redirect('admin_dashboard')

        # BUSINESS LOGIC: Delete the selected user.
        deleted_username = target_user.username

        with transaction.atomic():
            target_user.delete()

        messages.success(
            request,
            f'User "{deleted_username}" was successfully deleted.'
        )

        # BUSINESS LOGIC: Reload dashboard after deletion.
        return redirect('admin_dashboard')

    # BUSINESS LOGIC: Handle Admin's reset-password request.
    if request.method == 'POST' and request.POST.get('action') == 'reset_password':

        raw_user_id = request.POST.get('reset_user_id', '')
        target_user_id = parse_user_id(raw_user_id)
        admin_password = request.POST.get('admin_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        target_user = (
            User.objects.filter(pk=target_user_id).first()
            if target_user_id is not None else None
        )

        if not target_user:
            messages.error(request, 'The selected user no longer exists.')
            return redirect('admin_dashboard')

        # BUSINESS LOGIC: The Admin account is changed through Profile, not here.
        if is_designated_admin(target_user) or target_user.pk == request.user.pk:
            messages.error(request, 'The Admin password cannot be reset from this page.')
            return redirect('admin_dashboard')

        reset_error = ''

        # BUSINESS LOGIC: Verify Admin's password before allowing the reset.
        if not request.user.check_password(admin_password):
            reset_error = 'Incorrect Admin password. Please try again.'

        # BUSINESS LOGIC: Confirm both new password fields match.
        elif new_password != confirm_password:
            reset_error = 'New password and confirm password do not match.'

        else:
            try:
                # VALIDATION: apply Django's password rules (length, common, numeric...).
                validate_password(new_password, target_user)

            except ValidationError as error:
                reset_error = ' '.join(error.messages)

            else:
                # BUSINESS LOGIC: Save the new password securely.
                with transaction.atomic():
                    target_user.set_password(new_password)
                    target_user.save(update_fields=['password'])

                messages.success(
                    request,
                    f'Password for "{target_user.username}" was successfully reset.'
                )
                return redirect('admin_dashboard')

        context = get_dashboard_context()
        context.update({
            'reset_modal_open': True,
            'reset_error': reset_error,
            'reset_user_id': raw_user_id,
            'reset_username': target_user.username,
        })
        return render(request, 'accounts/admin_dashboard.html', context)

    # BUSINESS LOGIC: Display dashboard normally.
    context = get_dashboard_context()

    return render(request, 'accounts/admin_dashboard.html', context)


def user_logout(request):
    if request.method == 'POST':
        logout(request)

    return redirect('login')


@login_required
def user_profile(request):
    logged_in_user = request.user

    # BUSINESS LOGIC: Handle the Change Password form submission.
    if request.method == 'POST' and request.POST.get('action') == 'change_password':
        current_password = request.POST.get('current_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        password_message = ''

        # BUSINESS LOGIC: Verify that the current password is correct.
        if not logged_in_user.check_password(current_password):
            password_message = 'Your current password is incorrect.'

        # BUSINESS LOGIC: Confirm both new password fields match.
        elif new_password != confirm_password:
            password_message = 'New password and confirm password do not match.'

        # BUSINESS LOGIC: Prevent users from reusing their current password.
        elif logged_in_user.check_password(new_password):
            password_message = 'Your new password cannot be the same as your current password.'

        else:
            try:
                # VALIDATION: apply Django's password rules (length, common, numeric...).
                validate_password(new_password, logged_in_user)

            except ValidationError as error:
                password_message = ' '.join(error.messages)

            else:
                # BUSINESS LOGIC: Save the new password securely.
                with transaction.atomic():
                    logged_in_user.set_password(new_password)
                    logged_in_user.save()

                # BUSINESS LOGIC: Keep the user logged in after changing password.
                update_session_auth_hash(request, logged_in_user)

                # Redirect after POST so refreshing the page cannot resubmit the form.
                return redirect(f"{reverse('profile')}?password_changed=1")

        return render(request, 'accounts/profile.html', {
            'profile_user': logged_in_user,
            'password_message': password_message,
            'password_message_type': 'error',
            'password_modal_open': True,
        })

    context = {'profile_user': logged_in_user}

    # BUSINESS LOGIC: Show the success message after the redirect.
    if request.GET.get('password_changed') == '1':
        context['password_toast'] = 'Your password has been changed successfully!'

    # BUSINESS LOGIC: Display the logged-in user's database information.
    return render(request, 'accounts/profile.html', context)


@login_required
def user_settings(request):

    if request.method == 'POST':

        # BUSINESS LOGIC: Handle the Delete Account request.
        if request.POST.get('action') == 'delete_account':
            account = request.user

            # BUSINESS LOGIC: The designated Admin account can never be deleted.
            if is_designated_admin(account):
                messages.error(request, 'The Admin account cannot be deleted.')
                return redirect('settings')

            # BUSINESS LOGIC: Verify the user's password before deleting.
            if not account.check_password(request.POST.get('password', '')):
                return render(request, 'accounts/settings.html', {
                    'can_delete_account': True,
                    'delete_modal_open': True,
                    'delete_error': 'Incorrect password. Please try again.',
                })

            # BUSINESS LOGIC: Sign out, then delete the account and its data.
            with transaction.atomic():
                logout(request)
                account.delete()

            messages.success(request, 'Your account has been deleted successfully.')
            return redirect('login')

        # BUSINESS LOGIC: Save the logged-in user's background music preference.
        request.user.music_enabled = request.POST.get('music_enabled') == 'on'
        request.user.save(update_fields=['music_enabled'])

        messages.success(request, 'Settings updated successfully!')
        return redirect('settings')

    # BUSINESS LOGIC: Only Readers see Delete Account; the Admin never does.
    return render(request, 'accounts/settings.html', {
        'can_delete_account': not is_designated_admin(request.user),
    })