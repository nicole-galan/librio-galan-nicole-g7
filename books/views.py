from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import AddFromSearchForm, BookForm
from .models import Book


def get_user_book_or_404(request, book_id):
    # SECURITY: Only look inside the logged-in user's own books. A book that
    # belongs to someone else gets the same 404 as one that does not exist.
    return get_object_or_404(Book, pk=book_id, user=request.user)


@login_required
@require_POST
def add_book_from_search(request):
    query = request.POST.get('q', '').strip()
    form = AddFromSearchForm(request.POST, user=request.user)

    if form.is_valid():
        # BUSINESS LOGIC: Save the selected book under the logged-in user
        book = form.save(commit=False)
        book.user = request.user

        try:
            with transaction.atomic():
                book.save()
            messages.success(request, f'“{book.title}” was added to your shelf.')
        except IntegrityError:
            # Two identical requests arrived at the same time; the database rule won.
            messages.error(request, f'“{book.title}” is already on your shelf.')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                label = '' if field == '__all__' else f'{field.replace("_", " ").capitalize()}: '
                messages.error(request, f'{label}{error}')

    # Go back to the dashboard with the add-book modal still open on the same search
    return redirect(f"{reverse('reader_dashboard')}?{urlencode({'q': query})}#bookModal")


@login_required
def edit_book(request, book_id):
    book = get_user_book_or_404(request, book_id)

    if request.method == 'POST':
        form = BookForm(request.POST, instance=book, user=request.user)

        if form.is_valid():
            form.save()

            messages.success(request, f'“{book.title}” was updated.')
            return redirect('reader_dashboard')

    else:
        form = BookForm(instance=book, user=request.user)

    return render(request, 'books/book_form.html', {
        'form': form,
        'book': book
    })


@login_required
def delete_book(request, book_id):
    book = get_user_book_or_404(request, book_id)

    if request.method == 'POST':
        title = book.title
        book.delete()

        messages.success(request, f'“{title}” was removed from your shelf.')
        return redirect('reader_dashboard')

    # GET only shows the "Are you sure?" page; nothing is deleted.
    return render(request, 'books/book_confirm_delete.html', {'book': book})