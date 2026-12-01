from django.urls import path
from . import views

urlpatterns = [
    path('add/', views.add_book_from_search, name='add_book_from_search'),
    path('<int:book_id>/edit/', views.edit_book, name='edit_book'),
    path('<int:book_id>/delete/', views.delete_book, name='delete_book'),

    # NOTES
    path('<int:book_id>/notes/', views.book_notes, name='book_notes'),
    path('<int:book_id>/notes/add/', views.add_note, name='add_note'),
    path('<int:book_id>/notes/<int:note_id>/delete/', views.delete_note, name='delete_note'),

]
