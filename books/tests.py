from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from .forms import BookForm
from .models import Book

User = get_user_model()
PASSWORD = 'Str0ng-pass-123'


def make_user(username):
    return User.objects.create_user(
        username=username,
        email=f'{username}@example.com',
        password=PASSWORD
    )


def message_texts(response):
    return [str(message) for message in get_messages(response.wsgi_request)]


class BookValidationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.alice = make_user('alice')
        cls.bob = make_user('bob')
        cls.dune = Book.objects.create(
            user=cls.alice, google_book_id='abc123',
            title='Dune', author='Frank Herbert'
        )

    def setUp(self):
        self.client.login(username='alice', password=PASSWORD)
        self.add_url = reverse('add_book_from_search')
        self.back_url = (
            reverse('reader_dashboard') + '?' + urlencode({'q': 'emma'}) + '#bookModal'
        )

    def add(self, **overrides):
        data = {
            'q': 'emma',
            'google_book_id': 'xyz789',
            'title': 'Emma',
            'author': 'Jane Austen',
            'description': 'A novel.',
            'thumbnail': 'https://example.com/emma.jpg',
        }
        data.update(overrides)
        return self.client.post(self.add_url, data)

    def test_adds_a_valid_book(self):
        response = self.add()

        self.assertRedirects(response, self.back_url, fetch_redirect_response=False)
        book = Book.objects.get(title='Emma')
        self.assertEqual(book.user, self.alice)
        self.assertEqual(book.author, 'Jane Austen')
        self.assertIn('“Emma” was added to your shelf.', message_texts(response))

    def test_missing_title_is_rejected(self):
        response = self.add(title='   ')

        self.assertFalse(Book.objects.filter(author='Jane Austen').exists())
        self.assertIn(
            'Title: The book has no title, so it cannot be added.',
            message_texts(response)
        )

    def test_too_long_title_is_rejected(self):
        response = self.add(title='A' * 256)

        self.assertEqual(Book.objects.filter(user=self.alice).count(), 1)
        self.assertIn(
            'Title: The title must be 255 characters or fewer.',
            message_texts(response)
        )

    def test_invalid_thumbnail_is_rejected(self):
        response = self.add(thumbnail='javascript:alert(1)')

        self.assertFalse(Book.objects.filter(title='Emma').exists())
        self.assertTrue(any('Thumbnail' in text for text in message_texts(response)))

    def test_duplicate_google_id_is_rejected(self):
        response = self.add(google_book_id='abc123', title='Dune (Special)')

        self.assertEqual(Book.objects.filter(user=self.alice).count(), 1)
        self.assertIn(
            '“Dune (Special)” is already on your shelf.',
            message_texts(response)
        )

    def test_duplicate_title_and_author_ignores_case(self):
        response = self.add(google_book_id='', title='dune', author='FRANK HERBERT')

        self.assertEqual(Book.objects.filter(user=self.alice).count(), 1)
        self.assertIn('“dune” is already on your shelf.', message_texts(response))

    def test_another_user_can_save_the_same_book(self):
        self.client.logout()
        self.client.login(username='bob', password=PASSWORD)

        response = self.add(google_book_id='abc123', title='Dune', author='Frank Herbert')

        self.assertEqual(Book.objects.filter(user=self.bob).count(), 1)
        self.assertIn('“Dune” was added to your shelf.', message_texts(response))

    def test_form_requires_title_and_author(self):
        form = BookForm(data={'title': '', 'author': ''}, user=self.alice)

        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['title'], ['Please enter the book title.'])
        self.assertEqual(form.errors['author'], ['Please enter the author name.'])

    def test_edit_cannot_create_a_duplicate(self):
        other = Book.objects.create(user=self.alice, title='Emma', author='Jane Austen')

        response = self.client.post(
            reverse('edit_book', args=[other.book_id]),
            {'title': 'Dune', 'author': 'Frank Herbert', 'description': ''}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already have a book with this title and author')
        other.refresh_from_db()
        self.assertEqual(other.title, 'Emma')

    def test_edit_can_keep_the_same_title_and_author(self):
        response = self.client.post(
            reverse('edit_book', args=[self.dune.book_id]),
            {'title': 'Dune', 'author': 'Frank Herbert', 'description': 'Updated.'}
        )

        self.assertRedirects(response, reverse('reader_dashboard'))
        self.dune.refresh_from_db()
        self.assertEqual(self.dune.description, 'Updated.')

class BookSecurityTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.alice = make_user('alice')
        cls.bob = make_user('bob')
        cls.alice_book = Book.objects.create(
            user=cls.alice, title='Dune', author='Frank Herbert'
        )
        cls.bob_book = Book.objects.create(
            user=cls.bob, title='Emma', author='Jane Austen'
        )

    def login_as_alice(self):
        self.client.login(username='alice', password=PASSWORD)

    # ---- Logged-out visitors ------------------------------------------

    def test_anonymous_pages_redirect_to_login(self):
        urls = [
            reverse('reader_dashboard'),
            reverse('edit_book', args=[self.alice_book.book_id]),
            reverse('delete_book', args=[self.alice_book.book_id]),
        ]

        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn(reverse('login'), response.url)

    def test_anonymous_cannot_delete_or_add(self):
        delete = self.client.post(
            reverse('delete_book', args=[self.alice_book.book_id])
        )
        add = self.client.post(
            reverse('add_book_from_search'),
            {'title': 'Sneaky', 'author': 'Nobody'}
        )

        self.assertEqual(delete.status_code, 302)
        self.assertEqual(add.status_code, 302)
        self.assertEqual(Book.objects.count(), 2)

    # ---- Reading ------------------------------------------------------

    def test_dashboard_only_shows_the_users_own_books(self):
        self.login_as_alice()

        response = self.client.get(reverse('reader_dashboard'))

        self.assertContains(response, 'Dune')
        self.assertNotContains(response, 'Emma')

    # ---- Updating -----------------------------------------------------

    def test_cannot_open_or_edit_someone_elses_book(self):
        self.login_as_alice()
        url = reverse('edit_book', args=[self.bob_book.book_id])

        self.assertEqual(self.client.get(url).status_code, 404)

        response = self.client.post(url, {
            'title': 'Hacked', 'author': 'Alice', 'description': ''
        })

        self.assertEqual(response.status_code, 404)
        self.bob_book.refresh_from_db()
        self.assertEqual(self.bob_book.title, 'Emma')

    def test_owner_can_edit_their_book(self):
        self.login_as_alice()

        response = self.client.post(
            reverse('edit_book', args=[self.alice_book.book_id]),
            {'title': 'Dune Messiah', 'author': 'Frank Herbert', 'description': ''}
        )

        self.assertEqual(response.status_code, 302)
        self.alice_book.refresh_from_db()
        self.assertEqual(self.alice_book.title, 'Dune Messiah')

    # ---- Deleting -----------------------------------------------------

    def test_cannot_see_the_confirmation_page_or_delete_someone_elses_book(self):
        self.login_as_alice()
        url = reverse('delete_book', args=[self.bob_book.book_id])

        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(Book.objects.filter(pk=self.bob_book.pk).exists())

    def test_get_only_asks_for_confirmation_and_deletes_nothing(self):
        self.login_as_alice()

        response = self.client.get(
            reverse('delete_book', args=[self.alice_book.book_id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Book.objects.filter(pk=self.alice_book.pk).exists())

    def test_owner_can_delete_their_book(self):
        self.login_as_alice()

        response = self.client.post(
            reverse('delete_book', args=[self.alice_book.book_id])
        )

        self.assertRedirects(response, reverse('reader_dashboard'))
        self.assertFalse(Book.objects.filter(pk=self.alice_book.pk).exists())

    # ---- Creating -----------------------------------------------------

    def test_new_books_always_belong_to_the_logged_in_user(self):
        self.login_as_alice()

        self.client.post(reverse('add_book_from_search'), {
            'title': 'Emma Two',
            'author': 'Jane Austen',
            'user': self.bob.pk,
            'user_id': self.bob.pk,
        })

        self.assertEqual(Book.objects.get(title='Emma Two').user, self.alice)