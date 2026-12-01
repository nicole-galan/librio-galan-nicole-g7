from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from books.services import search_google_books
from .forms import UserRegistrationForm, UserProfileForm
from .models import User
from django.contrib import messages
from books.models import Book
from django.contrib.auth import update_session_auth_hash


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

def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            if user.role == User.Role.ADMIN:
                return redirect('admin_dashboard')

            return redirect('reader_dashboard')

    else:
        form = AuthenticationForm()

    return render(request, 'accounts/login.html', {'form': form})


@login_required
def reader_dashboard(request):
    if request.user.role != User.Role.READER:
        return HttpResponseForbidden('You are not auithorized to access this page.')

    # SECURITY: Only the logged-in user's own books are loaded
    books = Book.objects.filter(user=request.user).order_by('-created_at')

    # The add-book modal is opened by a "?q=" in the URL (no JavaScript needed)
    modal_open = 'q' in request.GET
    query = request.GET.get('q', '').strip()
    results = []
    search_error = None

    if query:
        try:
            # BUSINESS LOGIC: Search Google Books using the reader's query
            results = search_google_books(query)
        except Exception as e:
            search_error = str(e)

            # BUSINESS LOGIC: Mark results the user has already saved
            saved_ids = set(
                books.exclude(google_book_id='').values_list('google_book_id', flat=True)
            )

            for book in results:
                book['saved'] = book['google_book_id'] in saved_ids

    return render(request, 'accounts/reader_dashboard.html', {
        'books': books,
        'modal_open': modal_open,
        'query': query,
        'results': results,
        'search_error': search_error,
    })

@login_required
def admin_dashboard(request):
    if request.user.role != User.Role.ADMIN:
        return HttpResponseForbidden('You are not allowed to access this page.')

    return render(request, 'accounts/admin_dashboard.html')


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
        password_message_type = 'error'

        # BUSINESS LOGIC: Verify that the current password is correct.
        if not logged_in_user.check_password(current_password):
            password_message = 'Your current password is incorrect.'

        # BUSINESS LOGIC: Confirm both new password fields match.
        elif new_password != confirm_password:
            password_message = 'New password and confirm password do not match.'

        # BUSINESS LOGIC: Prevent users from reusing their current password.
        elif logged_in_user.check_password(new_password):
            password_message = 'Your new password cannot be the same as your current password.'

        # BUSINESS LOGIC: Save the new password securely.
        else:
            logged_in_user.set_password(new_password)
            logged_in_user.save()

            # BUSINESS LOGIC: Keep the user logged in after changing password.
            update_session_auth_hash(request, logged_in_user)

            password_message = 'Your password has been changed successfully!'
            password_message_type = 'success'

        return render(request, 'accounts/profile.html', {
            'profile_user': logged_in_user,
            'password_message': password_message,
            'password_message_type': password_message_type,
            'password_modal_open': True,
        })

    # BUSINESS LOGIC: Display the logged-in user's database information.
    return render(request, 'accounts/profile.html', {
        'profile_user': logged_in_user,
    })


@login_required
def user_settings(request):
    if request.user.role != User.Role.READER:
        return HttpResponseForbidden('You are not allowed to access this page.')

    if request.method == 'POST':
        # BUSINESS LOGIC: Save the reader's background music preference.
        request.user.music_enabled = request.POST.get('music_enabled') == 'on'
        request.user.save(update_fields=['music_enabled'])

        messages.success(request, 'Settings updated successfully!')
        return redirect('settings')

    return render(request, 'accounts/settings.html')
