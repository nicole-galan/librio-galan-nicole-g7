
from django.conf import settings
from django.db import models
from django.db.models import Q


class Book(models.Model):
    book_id = models.AutoField(primary_key=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='books'
    )

    # Google Books volume ID; blank for books that were not added from a search.
    google_book_id = models.CharField(max_length=64, blank=True)

    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    thumbnail = models.URLField(max_length=1000, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            # DATABASE RULE: one user cannot save the same Google Books volume twice.
            models.UniqueConstraint(
                fields=['user', 'google_book_id'],
                condition=~Q(google_book_id=''),
                name='unique_google_book_per_user',
            ),
        ]

    def __str__(self):
        return self.title


class Note(models.Model):
    note_id = models.AutoField(primary_key=True)

    # BUSINESS LOGIC: Each note belongs to one specific book.
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name='notes'
    )

    title = models.CharField(max_length=255)
    content = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title
