from .models import Book


def is_duplicate(user, title, author, google_book_id='', exclude_pk=None):
    """Return True if this user already has the same book on their shelf.

    A book counts as a duplicate when it has the same Google Books ID, or the
    same title and author (case-insensitive). Only the given user's books are
    checked, so two different users can each save the same book.
    """
    books = Book.objects.filter(user=user)

    if exclude_pk is not None:
        books = books.exclude(pk=exclude_pk)

    if google_book_id and books.filter(google_book_id=google_book_id).exists():
        return True

    return books.filter(
        title__iexact=title.strip(),
        author__iexact=author.strip()
    ).exists()