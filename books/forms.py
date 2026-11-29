from django import forms
from .models import Book

class BookForm(forms.ModelForm):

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
class AddFromSearchForm(forms.ModelForm):
    """Validates the hidden fields sent by the "Add to my shelf" buttons."""

    class Meta:
        model = Book
        fields = ['title', 'author', 'description', 'thumbnail']