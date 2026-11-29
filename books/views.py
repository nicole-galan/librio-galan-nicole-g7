from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import AddFromSearchForm


@login_required
@require_POST
def add_book_from_search(request):
    query = request.POST.get('q', '').strip()
    form = AddFromSearchForm(request.POST)

    if form.is_valid():
        # BUSINESS LOGIC: Save the selected book under the logged-in user
        book = form.save(commit=False)
        book.user = request.user
        book.save()

        messages.success(request, f'“{book.title}” was added to your shelf.')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                label = '' if field == '__all__' else f'{field.replace("_", " ").capitalize()}: '
                messages.error(request, f'{label}{error}')

    # Go back to the dashboard with the add-book modal still open on the same search
    return redirect(f"{reverse('reader_dashboard')}?{urlencode({'q': query})}#bookModal")