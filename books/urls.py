from django.urls import path
from . import views

urlpatterns = [
    # BUSINESS LOGIC: Save a selected Google Books result to the user's bookshelf
    path('add/', views.add_book_from_search, name='add_book_from_search'),
    
    # BUSINESS LOGIC: Edit a book that belongs to the logged-in user
    path('<int:book_id>/edit/', views.edit_book, name='edit_book'),

    # BUSINESS LOGIC: Remove a book that belongs to the logged-in user
    path('<int:book_id>/delete/', views.delete_book, name='delete_book'),
]