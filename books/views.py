
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import JsonResponse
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

@login_required
@require_POST
def add_book_from_search(request):
    form = AddFromSearchForm(request.POST, user=request.user)

    if form.is_valid():
        book = form.save(commit=False)
        book.user = request.user

        try:
            with transaction.atomic():
                book.save()

            # BUSINESS LOGIC: Prepare the saved book information for the dashboard.
            book_data = {
                'book_id': book.book_id,
                'title': book.title,
                'author': book.author,
                'thumbnail': book.thumbnail,
                'notes_url': reverse('book_notes', args=[book.book_id]),
                'delete_url': reverse('delete_book', args=[book.book_id]),
            }

            # BUSINESS LOGIC: Return the saved book and success message as JSON.
            return JsonResponse({
                'success': True,
                'message': f'“{book.title}” was added to your shelf.',
                'book': book_data,
            })

        except IntegrityError:
            return JsonResponse({
                'success': False,
                'message': f'“{book.title}” is already on your shelf.'
            }, status=409)

    # BUSINESS LOGIC: Return validation errors as JSON.
    errors = []

    for field, field_errors in form.errors.items():
        for error in field_errors:
            label = '' if field == '__all__' else f'{field.replace("_", " ").capitalize()}: '
            errors.append(f'{label}{error}')

    return JsonResponse({
        'success': False,
        'message': ' '.join(errors)
    }, status=400)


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
