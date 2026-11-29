from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .services import search_google_books

from .models import Book
from .forms import BookForm


@login_required
def book_list(request):
    # BUSINESS LOGIC: Display only books owned by the logged-in user
    books = Book.objects.filter(user=request.user).order_by('-created_at')

    return render(request, 'books/book_list.html', {
        'books': books
    })


@login_required
def add_book(request):
    if request.method == 'POST':
        form = BookForm(request.POST)

        if form.is_valid():
            # BUSINESS LOGIC: Automatically assign the logged-in user as the book owner
            book = form.save(commit=False)
            book.user = request.user
            book.save()

            messages.success(request, 'Book added successfully!')
            return redirect('book_list')

    else:
        form = BookForm()

    return render(request, 'books/book_form.html', {
        'form': form,
        'page_title': 'Add Book'
    })


@login_required
def search_books(request):
    query = request.GET.get('q', '').strip()
    books = []
    error = None

    if query:
        try:
            # BUSINESS LOGIC: Search Google Books using the reader's query
            books = search_google_books(query)

            if not books:
                messages.info(request, 'No matching books found.')

        except Exception as e:
            error = str(e)
            messages.error(request, error)

    return render(request, 'books/search_books.html', {
        'query': query,
        'books': books
    })

