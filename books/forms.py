from django import forms

from .duplicates import is_duplicate
from .models import Book, Note

MAX_DESCRIPTION_LENGTH = 5000
MAX_NOTE_LENGTH = 5000

class DescriptionLimitMixin:

    def clean_description(self):
        description = self.cleaned_data.get('description', '').strip()

        if len(description) > MAX_DESCRIPTION_LENGTH:
            raise forms.ValidationError(
                f'The description must be {MAX_DESCRIPTION_LENGTH} characters or fewer.'
            )

        return description


class BookForm(DescriptionLimitMixin, forms.ModelForm):

    class Meta:
        model = Book
        fields = ['title', 'author', 'description']

        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Enter book title'
            }),
            'author': forms.TextInput(attrs={
                'placeholder': 'Enter author name'
            }),
            'description': forms.Textarea(attrs={
                'placeholder': 'Write a short description',
                'rows': 4
            }),
        }

        error_messages = {
            'title': {
                'required': 'Please enter the book title.',
                'max_length': 'The title must be 255 characters or fewer.',
            },
            'author': {
                'required': 'Please enter the author name.',
                'max_length': 'The author name must be 255 characters or fewer.',
            },
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean(self):
        cleaned_data = super().clean()

        title = cleaned_data.get('title')
        author = cleaned_data.get('author')

        # BUSINESS LOGIC: Prevent the same user from saving the same book twice
        if self.user and title and author and is_duplicate(
            self.user, title, author, exclude_pk=self.instance.pk
        ):
            raise forms.ValidationError(
                'You already have a book with this title and author on your shelf.'
            )

        return cleaned_data


class AddFromSearchForm(DescriptionLimitMixin, forms.ModelForm):
    """Validates the hidden fields sent by the "Add to my shelf" buttons."""

    class Meta:
        model = Book
        fields = ['google_book_id', 'title', 'author', 'description', 'thumbnail']

        error_messages = {
            'title': {
                'required': 'The book has no title, so it cannot be added.',
                'max_length': 'The title must be 255 characters or fewer.',
            },
            'author': {
                'required': 'The book has no author, so it cannot be added.',
                'max_length': 'The author name must be 255 characters or fewer.',
            },
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean(self):
        cleaned_data = super().clean()

        title = cleaned_data.get('title')
        author = cleaned_data.get('author')
        google_book_id = cleaned_data.get('google_book_id', '')

        # BUSINESS LOGIC: Prevent duplicates on this user's shelf
        if self.user and title and author and is_duplicate(
            self.user, title, author, google_book_id
        ):
            raise forms.ValidationError(f'“{title}” is already on your shelf.')

        return cleaned_data



class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ['title', 'content']
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Note title',
                'class': 'note-title-input'
            }),
            'content': forms.Textarea(attrs={
                'placeholder': 'Write your thoughts, feelings, or annotations...',
                'class': 'note-content-input'
            }),
        }

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if not title:
            raise forms.ValidationError('Please enter a note title.')
        return title

    def clean_content(self):
        content = self.cleaned_data['content'].strip()
        if not content:
            raise forms.ValidationError('Please write something in your note.')
        if len(content) > MAX_NOTE_LENGTH:
            raise forms.ValidationError(
                f'Your note must be {MAX_NOTE_LENGTH} characters or fewer.'
            )
        return content
