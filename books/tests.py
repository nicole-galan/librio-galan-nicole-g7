from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .forms import BookForm
from .models import Book, Note

User = get_user_model()
PASSWORD = 'Str0ng-pass-123'


def make_reader(username):
    return User.objects.create_user(
        username=username,
        email=f'{username}@example.com',
        password=PASSWORD,
    )


def make_admin():
    # The designated Admin account is username "admin" + this email, role ADMIN.
    return User.objects.create_user(
        username='admin',
        email='admin.librio@gmail.com',
        password=PASSWORD,
        role=User.Role.ADMIN,
    )


# ---------------------------------------------------------------------------
# CREATE  (search result -> "Add to my shelf")
# ---------------------------------------------------------------------------
class AddBookTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.alice = make_reader('alice')
        cls.bob = make_reader('bob')
        cls.dune = Book.objects.create(
            user=cls.alice, google_book_id='abc123',
            title='Dune', author='Frank Herbert',
        )

    def setUp(self):
        self.client.login(username='alice', password=PASSWORD)
        self.url = reverse('add_book_from_search')

    def add(self, **overrides):
        data = {
            'google_book_id': 'xyz789',
            'title': 'Emma',
            'author': 'Jane Austen',
            'description': 'A novel.',
            'thumbnail': 'https://example.com/emma.jpg',
        }
        data.update(overrides)
        return self.client.post(self.url, data)

    # TEST 1 - valid input
    def test_valid_book_is_added_to_own_shelf(self):
        response = self.add()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertIn('was added to your shelf', response.json()['message'])

        book = Book.objects.get(title='Emma')
        self.assertEqual(book.user, self.alice)
        self.assertEqual(book.author, 'Jane Austen')

    # TEST 2 - invalid input (missing title)
    def test_missing_title_is_rejected(self):
        response = self.add(title='   ')

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['success'])
        self.assertIn('no title', response.json()['message'])
        self.assertEqual(Book.objects.filter(user=self.alice).count(), 1)

    # TEST 3 - invalid input (title too long)
    def test_too_long_title_is_rejected(self):
        response = self.add(title='A' * 256)

        self.assertEqual(response.status_code, 400)
        self.assertIn('255 characters or fewer', response.json()['message'])
        self.assertEqual(Book.objects.filter(user=self.alice).count(), 1)

    # TEST 4 - invalid input (unsafe thumbnail link)
    def test_unsafe_thumbnail_is_rejected(self):
        response = self.add(thumbnail='javascript:alert(1)')

        self.assertEqual(response.status_code, 400)
        self.assertIn('Thumbnail', response.json()['message'])
        self.assertFalse(Book.objects.filter(title='Emma').exists())

    # TEST 5 - business rule: no duplicates (same Google Books ID)
    def test_duplicate_google_book_id_is_rejected(self):
        response = self.add(google_book_id='abc123', title='Dune (Special)')

        self.assertEqual(response.status_code, 400)
        self.assertIn('already on your shelf', response.json()['message'])
        self.assertEqual(Book.objects.filter(user=self.alice).count(), 1)

    # TEST 6 - business rule: no duplicates (same title + author, any case)
    def test_duplicate_title_and_author_ignores_case(self):
        response = self.add(google_book_id='', title='dune', author='FRANK HERBERT')

        self.assertEqual(response.status_code, 400)
        self.assertIn('already on your shelf', response.json()['message'])
        self.assertEqual(Book.objects.filter(user=self.alice).count(), 1)

    # TEST 7 - another user may save the same book
    def test_another_user_can_save_the_same_book(self):
        self.client.logout()
        self.client.login(username='bob', password=PASSWORD)

        response = self.add(google_book_id='abc123', title='Dune', author='Frank Herbert')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Book.objects.filter(user=self.bob).count(), 1)

    # TEST 8 - the owner cannot be faked in the request
    def test_new_book_always_belongs_to_logged_in_user(self):
        self.add(title='Mine', google_book_id='m1', user=self.bob.pk, user_id=self.bob.pk)

        self.assertEqual(Book.objects.get(title='Mine').user, self.alice)

    # TEST 9 - adding must use POST
    def test_add_book_rejects_get_requests(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 405)


# ---------------------------------------------------------------------------
# READ  (My Bookshelf + Google Books search page)
# ---------------------------------------------------------------------------
class ReadBookshelfTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.alice = make_reader('alice')
        cls.bob = make_reader('bob')
        Book.objects.create(user=cls.alice, title='Alice Private Book', author='A. Author')
        Book.objects.create(user=cls.bob, title='Bob Private Book', author='B. Author')

    # TEST 10 - a user only sees their own books
    def test_bookshelf_shows_only_own_books(self):
        self.client.login(username='alice', password=PASSWORD)

        response = self.client.get(reverse('reader_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Alice Private Book')
        self.assertNotContains(response, 'Bob Private Book')

    # TEST 11 - Google Books search is shown (API is mocked, no internet needed)
    @patch('accounts.views.search_google_books')
    def test_search_results_are_displayed(self, mock_search):
        mock_search.return_value = [{
            'google_book_id': 'g1',
            'title': 'Mocked Search Result',
            'authors': ['Some Author'],
            'description': 'About the book.',
            'thumbnail': '',
        }]
        self.client.login(username='alice', password=PASSWORD)

        response = self.client.get(reverse('reader_dashboard'), {'q': 'mocked'})

        self.assertContains(response, 'Mocked Search Result')
        mock_search.assert_called_once_with('mocked')

    # TEST 12 - a search that is too long is rejected before calling the API
    @patch('accounts.views.search_google_books')
    def test_too_long_search_is_rejected(self, mock_search):
        self.client.login(username='alice', password=PASSWORD)

        response = self.client.get(reverse('reader_dashboard'), {'q': 'a' * 101})

        self.assertContains(response, 'Please keep your search to 100 characters or fewer.')
        mock_search.assert_not_called()


# ---------------------------------------------------------------------------
# UPDATE
# ---------------------------------------------------------------------------
class EditBookTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.alice = make_reader('alice')
        cls.dune = Book.objects.create(user=cls.alice, title='Dune', author='Frank Herbert')
        cls.emma = Book.objects.create(user=cls.alice, title='Emma', author='Jane Austen')

    def setUp(self):
        self.client.login(username='alice', password=PASSWORD)

    # TEST 13 - valid edit
    def test_owner_can_edit_book(self):
        response = self.client.post(
            reverse('edit_book', args=[self.dune.book_id]),
            {'title': 'Dune Messiah', 'author': 'Frank Herbert', 'description': 'Sequel.'},
        )

        self.assertRedirects(response, reverse('reader_dashboard'))
        self.dune.refresh_from_db()
        self.assertEqual(self.dune.title, 'Dune Messiah')

    # TEST 14 - invalid edit (empty title / author)
    def test_empty_fields_are_rejected(self):
        response = self.client.post(
            reverse('edit_book', args=[self.dune.book_id]),
            {'title': '', 'author': '', 'description': ''},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter the book title.')
        self.assertContains(response, 'Please enter the author name.')
        self.dune.refresh_from_db()
        self.assertEqual(self.dune.title, 'Dune')

    # TEST 15 - an edit cannot create a duplicate
    def test_edit_cannot_create_a_duplicate(self):
        response = self.client.post(
            reverse('edit_book', args=[self.emma.book_id]),
            {'title': 'dune', 'author': 'frank herbert', 'description': ''},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already have a book with this title and author')
        self.emma.refresh_from_db()
        self.assertEqual(self.emma.title, 'Emma')

    # TEST 16 - description too long
    def test_description_length_is_limited(self):
        form = BookForm(
            data={'title': 'Dune', 'author': 'Frank Herbert', 'description': 'x' * 5001},
            instance=self.dune,
            user=self.alice,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('description', form.errors)


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
class DeleteBookTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.alice = make_reader('alice')
        cls.book = Book.objects.create(user=cls.alice, title='Dune', author='Frank Herbert')

    def setUp(self):
        self.client.login(username='alice', password=PASSWORD)
        self.url = reverse('delete_book', args=[self.book.book_id])

    # TEST 17 - GET only asks for confirmation, it never deletes
    def test_get_shows_confirmation_and_deletes_nothing(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'books/book_confirm_delete.html')
        self.assertTrue(Book.objects.filter(pk=self.book.pk).exists())

    # TEST 18 - POST deletes the book
    def test_post_deletes_the_book(self):
        response = self.client.post(self.url)

        self.assertRedirects(response, reverse('reader_dashboard'))
        self.assertFalse(Book.objects.filter(pk=self.book.pk).exists())

    # TEST 19 - deleting a book also removes its notes (on_delete=CASCADE)
    def test_deleting_a_book_removes_its_notes(self):
        Note.objects.create(book=self.book, title='N', content='Body')

        self.client.post(self.url)

        self.assertEqual(Note.objects.count(), 0)


# ---------------------------------------------------------------------------
# NOTES
# ---------------------------------------------------------------------------
class NoteTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.alice = make_reader('alice')
        cls.book = Book.objects.create(user=cls.alice, title='Dune', author='Frank Herbert')

    def setUp(self):
        self.client.login(username='alice', password=PASSWORD)
        self.add_url = reverse('add_note', args=[self.book.book_id])

    # TEST 20 - valid note
    def test_valid_note_is_added(self):
        self.client.post(self.add_url, {'title': 'Chapter 1', 'content': 'Great start.'})

        self.assertEqual(self.book.notes.count(), 1)

    # TEST 21 - invalid note (blank)
    def test_blank_note_is_rejected(self):
        self.client.post(self.add_url, {'title': '   ', 'content': '   '})

        self.assertEqual(self.book.notes.count(), 0)

    # TEST 22 - invalid note (too long)
    def test_too_long_note_is_rejected(self):
        self.client.post(self.add_url, {'title': 'Long', 'content': 'x' * 5001})

        self.assertEqual(self.book.notes.count(), 0)

    # TEST 23 - removing a note must use POST
    def test_note_removal_rejects_get(self):
        note = Note.objects.create(book=self.book, title='N', content='Body')

        response = self.client.get(
            reverse('delete_note', args=[self.book.book_id, note.pk])
        )

        self.assertEqual(response.status_code, 405)
        self.assertTrue(Note.objects.filter(pk=note.pk).exists())


# ---------------------------------------------------------------------------
# SECURITY / ACCESS CONTROL
# ---------------------------------------------------------------------------
class AccessControlTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.alice = make_reader('alice')
        cls.bob = make_reader('bob')
        cls.admin = make_admin()
        cls.alice_book = Book.objects.create(user=cls.alice, title='Dune', author='Frank Herbert')
        cls.bob_book = Book.objects.create(user=cls.bob, title='Emma', author='Jane Austen')
        cls.bob_note = Note.objects.create(book=cls.bob_book, title='Private', content='Secret')

    # TEST 24 - login required on every bookshelf page
    def test_login_required_for_every_bookshelf_page(self):
        urls = [
            reverse('reader_dashboard'),
            reverse('edit_book', args=[self.alice_book.book_id]),
            reverse('delete_book', args=[self.alice_book.book_id]),
            reverse('book_notes', args=[self.alice_book.book_id]),
        ]

        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn(reverse('login'), response.url)

    # TEST 25 - a visitor who is not logged in cannot add or delete
    def test_anonymous_cannot_add_or_delete(self):
        delete = self.client.post(reverse('delete_book', args=[self.alice_book.book_id]))
        add = self.client.post(
            reverse('add_book_from_search'), {'title': 'Sneaky', 'author': 'Nobody'}
        )

        self.assertEqual(delete.status_code, 302)
        self.assertEqual(add.status_code, 302)
        self.assertEqual(Book.objects.count(), 2)

    # TEST 26 - blocked access to another user's record (view / edit)
    def test_cannot_open_or_edit_someone_elses_book(self):
        self.client.login(username='alice', password=PASSWORD)
        url = reverse('edit_book', args=[self.bob_book.book_id])

        self.assertEqual(self.client.get(url).status_code, 404)

        response = self.client.post(
            url, {'title': 'Hacked', 'author': 'Alice', 'description': ''}
        )

        self.assertEqual(response.status_code, 404)
        self.bob_book.refresh_from_db()
        self.assertEqual(self.bob_book.title, 'Emma')

    # TEST 27 - blocked access to another user's record (delete)
    def test_cannot_delete_someone_elses_book(self):
        self.client.login(username='alice', password=PASSWORD)
        url = reverse('delete_book', args=[self.bob_book.book_id])

        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(Book.objects.filter(pk=self.bob_book.pk).exists())

    # TEST 28 - blocked access to another user's notes
    def test_cannot_read_or_delete_someone_elses_notes(self):
        self.client.login(username='alice', password=PASSWORD)

        notes_page = reverse('book_notes', args=[self.bob_book.book_id])
        delete_note = reverse('delete_note', args=[self.bob_book.book_id, self.bob_note.pk])

        self.assertEqual(self.client.get(notes_page).status_code, 404)
        self.assertEqual(self.client.post(delete_note).status_code, 404)
        self.assertTrue(Note.objects.filter(pk=self.bob_note.pk).exists())

    # TEST 29 - role is checked in the view: Admin cannot use the bookshelf
    def test_admin_is_blocked_from_bookshelf_views(self):
        self.client.login(username='admin', password=PASSWORD)

        dashboard = self.client.get(reverse('reader_dashboard'))
        add = self.client.post(
            reverse('add_book_from_search'),
            {'google_book_id': 'z1', 'title': 'Nope', 'author': 'Nobody'},
        )

        self.assertEqual(dashboard.status_code, 403)
        self.assertEqual(add.status_code, 403)
        self.assertFalse(Book.objects.filter(title='Nope').exists())

    # TEST 30 - a wrong ID shows the custom 404 page, not a crash
    def test_unknown_book_id_shows_custom_404_page(self):
        self.client.login(username='alice', password=PASSWORD)

        response = self.client.get(reverse('edit_book', args=[999999]))

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')

    # TEST 31 - the 403 page is custom too
    def test_forbidden_page_uses_custom_403_template(self):
        self.client.login(username='admin', password=PASSWORD)

        response = self.client.get(reverse('reader_dashboard'))

        self.assertTemplateUsed(response, '403.html')
