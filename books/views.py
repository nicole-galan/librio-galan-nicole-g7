
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import AddFromSearchForm, BookForm, NoteForm
from .models import Book, Note


def get_user_book_or_404(request, book_id):
    # SECURITY: Only access books belonging to the logged-in user.
    return get_object_or_404(Book, pk=book_id, user=request.user)


@login_required
@require_POST
def add_book_from_search(request):
    query = request.POST.get('q', '').strip()
    form = AddFromSearchForm(request.POST, user=request.user)

    if form.is_valid():
        book = form.save(commit=False)
        book.user = request.user

        try:
            with transaction.atomic():
                book.save()
            messages.success(request, f'“{book.title}” was added to your shelf.')
        except IntegrityError:
            messages.error(request, f'“{book.title}” is already on your shelf.')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                label = '' if field == '__all__' else f'{field.replace("_", " ").capitalize()}: '
                messages.error(request, f'{label}{error}')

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

    return render(request, 'books/book_confirm_delete.html', {'book': book})



@login_required
def book_notes(request, book_id):
    book = get_user_book_or_404(request, book_id)

    # BUSINESS LOGIC: Only show notes belonging to this book.
    notes = book.notes.all().order_by('-created_at')

    return render(request, 'books/book_notes.html', {
        'book': book,
        'notes': notes,
        'note_form': NoteForm(),
        'modal_open': request.GET.get('modal_open') == '1',
    })


@login_required
@require_POST
def delete_note(request, book_id, note_id):
    book = get_user_book_or_404(request, book_id)

    # SECURITY: Only delete a note belonging to this user's selected book.
    note = get_object_or_404(Note, pk=note_id, book=book)

    note_title = note.title
    note.delete()

    messages.success(request, f'“{note_title}” was removed successfully.')
    return redirect('book_notes', book_id=book.book_id)



@login_required
@require_POST
def add_note(request, book_id):
    book = get_user_book_or_404(request, book_id)
    form = NoteForm(request.POST)

    if form.is_valid():
        note = form.save(commit=False)
        note.book = book
        note.save()

        messages.success(request, f'“{note.title}” was added successfully.')
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)

    return redirect(
        f"{reverse('book_notes', args=[book.book_id])}?modal_open=1#addNoteModal"
    )
