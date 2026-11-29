from django.urls import path
from . import views

urlpatterns = [
    # BUSINESS LOGIC: Save a selected Google Books result to the user's bookshelf
    path('add/', views.add_book_from_search, name='add_book_from_search'),
]