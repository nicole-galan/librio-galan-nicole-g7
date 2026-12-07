from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
PASSWORD = 'Str0ng-pass-123'


def register_data(**overrides):
    data = {
        'username': 'newreader',
        'email': 'newreader@example.com',
        'password1': PASSWORD,
        'password2': PASSWORD,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# PD2 issues ISS-01 to ISS-03: registration validation
# ---------------------------------------------------------------------------
class RegistrationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.existing = User.objects.create_user(
            username='nicoleee', email='n@gmail.com', password=PASSWORD
        )

    def setUp(self):
        self.url = reverse('register')

    def test_valid_registration_creates_a_reader_account(self):
        response = self.client.post(self.url, register_data())

        self.assertRedirects(response, reverse('login'))
        user = User.objects.get(username='newreader')
        self.assertEqual(user.role, User.Role.READER)

    # ISS-01
    def test_duplicate_username_shows_an_error(self):
        response = self.client.post(self.url, register_data(username='NICOLEEE'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This username is already taken')
        self.assertEqual(User.objects.count(), 1)

    # ISS-02
    def test_invalid_email_shows_an_error(self):
        response = self.client.post(self.url, register_data(email='not-an-email'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Enter a valid email address')
        self.assertFalse(User.objects.filter(username='newreader').exists())

    def test_duplicate_email_shows_an_error(self):
        response = self.client.post(self.url, register_data(email='N@GMAIL.COM'))

        self.assertContains(response, 'An account with this email address already exists')
        self.assertFalse(User.objects.filter(username='newreader').exists())

    # ISS-03
    def test_password_mismatch_shows_an_error(self):
        response = self.client.post(self.url, register_data(password2='Different-pass-999'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Password and Confirm Password do not match.')
        self.assertFalse(User.objects.filter(username='newreader').exists())

    def test_weak_password_is_rejected(self):
        response = self.client.post(
            self.url, register_data(password1='12345678', password2='12345678')
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='newreader').exists())


# ---------------------------------------------------------------------------
# PD2 issue ISS-04: login success message  + role-based dashboards
# ---------------------------------------------------------------------------
class LoginTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.reader = User.objects.create_user(
            username='alice', email='alice@example.com', password=PASSWORD
        )
        cls.admin = User.objects.create_user(
            username='admin', email='admin.librio@gmail.com',
            password=PASSWORD, role=User.Role.ADMIN,
        )

    def test_reader_login_shows_success_message(self):
        response = self.client.post(
            reverse('login'), {'username': 'alice', 'password': PASSWORD}, follow=True
        )

        self.assertRedirects(response, reverse('reader_dashboard'))
        self.assertContains(response, 'signed in successfully')

    def test_admin_login_goes_to_admin_dashboard_with_message(self):
        response = self.client.post(
            reverse('login'), {'username': 'admin', 'password': PASSWORD}, follow=True
        )

        self.assertRedirects(response, reverse('admin_dashboard'))
        self.assertContains(response, 'signed in successfully')

    def test_wrong_password_shows_an_error(self):
        response = self.client.post(
            reverse('login'), {'username': 'alice', 'password': 'wrong-pass'}
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a correct username, email, or password')

    def test_reader_cannot_open_admin_dashboard(self):
        self.client.login(username='alice', password=PASSWORD)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 403)

    def test_admin_dashboard_requires_login(self):
        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)


# ---------------------------------------------------------------------------
# User profile: change password
# ---------------------------------------------------------------------------
class ProfilePasswordTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='alice', email='alice@example.com', password=PASSWORD
        )

    def setUp(self):
        self.client.login(username='alice', password=PASSWORD)
        self.url = reverse('profile')

    def change(self, **overrides):
        data = {
            'action': 'change_password',
            'current_password': PASSWORD,
            'new_password': 'N3w-Strong-pass-456',
            'confirm_password': 'N3w-Strong-pass-456',
        }
        data.update(overrides)
        return self.client.post(self.url, data)

    def test_profile_requires_login(self):
        self.client.logout()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)

    def test_password_can_be_changed(self):
        response = self.change()

        self.assertRedirects(response, self.url + '?password_changed=1')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('N3w-Strong-pass-456'))

    def test_wrong_current_password_is_rejected(self):
        response = self.change(current_password='not-my-password')

        self.assertContains(response, 'Your current password is incorrect.')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_weak_new_password_is_rejected(self):
        response = self.change(new_password='12345678', confirm_password='12345678')

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))


# ---------------------------------------------------------------------------
# Admin dashboard: invalid IDs must not crash the page
# ---------------------------------------------------------------------------
class AdminDeleteUserTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username='admin', email='admin.librio@gmail.com',
            password=PASSWORD, role=User.Role.ADMIN,
        )
        cls.reader = User.objects.create_user(
            username='alice', email='alice@example.com', password=PASSWORD
        )

    def setUp(self):
        self.client.login(username='admin', password=PASSWORD)
        self.url = reverse('admin_dashboard')

    def test_invalid_user_id_does_not_crash(self):
        response = self.client.post(self.url, {
            'action': 'delete_user',
            'delete_user_id': 'abc',
            'admin_password': PASSWORD,
        })

        self.assertEqual(response.status_code, 302)
        self.assertEqual(User.objects.count(), 2)

    def test_wrong_admin_password_does_not_delete(self):
        response = self.client.post(self.url, {
            'action': 'delete_user',
            'delete_user_id': self.reader.pk,
            'admin_password': 'wrong',
        })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.reader.pk).exists())

    def test_admin_can_delete_a_reader(self):
        self.client.post(self.url, {
            'action': 'delete_user',
            'delete_user_id': self.reader.pk,
            'admin_password': PASSWORD,
        })

        self.assertFalse(User.objects.filter(pk=self.reader.pk).exists())


# ---------------------------------------------------------------------------
# Admin dashboard: reset a user's password
# ---------------------------------------------------------------------------
class AdminResetPasswordTests(TestCase):

    NEW_PASSWORD = 'Brand-new-pass-456'

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username='admin', email='admin.librio@gmail.com',
            password=PASSWORD, role=User.Role.ADMIN,
        )
        cls.reader = User.objects.create_user(
            username='alice', email='alice@example.com', password=PASSWORD
        )

    def setUp(self):
        self.client.login(username='admin', password=PASSWORD)
        self.url = reverse('admin_dashboard')

    def post_reset(self, **overrides):
        data = {
            'action': 'reset_password',
            'reset_user_id': self.reader.pk,
            'admin_password': PASSWORD,
            'new_password': self.NEW_PASSWORD,
            'confirm_password': self.NEW_PASSWORD,
        }
        data.update(overrides)
        return self.client.post(self.url, data)

    def test_admin_can_reset_a_reader_password(self):
        response = self.post_reset()

        self.assertEqual(response.status_code, 302)
        self.reader.refresh_from_db()
        self.assertTrue(self.reader.check_password(self.NEW_PASSWORD))

    def test_wrong_admin_password_does_not_reset(self):
        response = self.post_reset(admin_password='wrong')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Incorrect Admin password.')
        self.reader.refresh_from_db()
        self.assertTrue(self.reader.check_password(PASSWORD))

    def test_mismatched_passwords_do_not_reset(self):
        response = self.post_reset(confirm_password='Something-else-789')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'do not match')
        self.reader.refresh_from_db()
        self.assertTrue(self.reader.check_password(PASSWORD))

    def test_weak_password_is_rejected(self):
        response = self.post_reset(new_password='123', confirm_password='123')

        self.assertEqual(response.status_code, 200)
        self.reader.refresh_from_db()
        self.assertTrue(self.reader.check_password(PASSWORD))

    def test_invalid_user_id_does_not_crash(self):
        response = self.post_reset(reset_user_id='abc')

        self.assertEqual(response.status_code, 302)

    def test_admin_account_cannot_be_reset_here(self):
        response = self.post_reset(reset_user_id=self.admin.pk)

        self.assertEqual(response.status_code, 302)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(PASSWORD))

    def test_reader_cannot_reset_passwords(self):
        self.client.logout()
        self.client.login(username='alice', password=PASSWORD)

        response = self.post_reset()

        self.assertEqual(response.status_code, 403)
        self.reader.refresh_from_db()
        self.assertTrue(self.reader.check_password(PASSWORD))


# ---------------------------------------------------------------------------
# Admin dashboard: full user list and Last Login column
# ---------------------------------------------------------------------------
class AdminUserListTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username='admin', email='admin.librio@gmail.com',
            password=PASSWORD, role=User.Role.ADMIN,
        )
        for number in range(12):
            User.objects.create_user(
                username=f'reader{number}',
                email=f'reader{number}@example.com',
                password=PASSWORD,
            )

    def setUp(self):
        self.client.login(username='admin', password=PASSWORD)
        self.url = reverse('admin_dashboard')

    def test_every_user_is_listed_across_pages(self):
        first = self.client.get(self.url)
        second = self.client.get(self.url, {'page': 2})

        self.assertEqual(len(first.context['users_page']), 10)
        self.assertEqual(len(second.context['users_page']), 3)

    def test_invalid_page_number_does_not_crash(self):
        response = self.client.get(self.url, {'page': 'abc'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['users_page'].number, 1)

    def test_dashboard_shows_last_login_column(self):
        response = self.client.get(self.url)

        self.assertContains(response, 'Last Login')
        self.assertContains(response, 'Never')


# ---------------------------------------------------------------------------
# Sign in with username OR email
# ---------------------------------------------------------------------------
class EmailLoginTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='alice', email='alice@example.com', password=PASSWORD
        )

    def test_login_with_email(self):
        response = self.client.post(
            reverse('login'), {'username': 'alice@example.com', 'password': PASSWORD}
        )
        self.assertRedirects(response, reverse('reader_dashboard'))

    def test_login_with_email_ignores_case(self):
        response = self.client.post(
            reverse('login'), {'username': 'Alice@Example.com', 'password': PASSWORD}
        )
        self.assertRedirects(response, reverse('reader_dashboard'))

    def test_login_with_username_still_works(self):
        response = self.client.post(
            reverse('login'), {'username': 'alice', 'password': PASSWORD}
        )
        self.assertRedirects(response, reverse('reader_dashboard'))

    def test_wrong_password_with_email_is_rejected(self):
        response = self.client.post(
            reverse('login'), {'username': 'alice@example.com', 'password': 'wrong-pass-1'}
        )
        self.assertEqual(response.status_code, 200)
