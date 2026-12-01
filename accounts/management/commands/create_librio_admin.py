from django.core.management.base import BaseCommand
from accounts.models import User


class Command(BaseCommand):
    help = 'Create or update the LIBRIO admin account'

    def handle(self, *args, **options):

        # BUSINESS LOGIC: Find the existing admin account or create it.
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin.librio@gmail.com',
                'role': User.Role.ADMIN,
            }
        )

        # BUSINESS LOGIC: Ensure the admin account has the correct details.
        admin_user.email = 'admin.librio@gmail.com'
        admin_user.role = User.Role.ADMIN
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.set_password('admin00')

        admin_user.save()

        if created:
            self.stdout.write(
                self.style.SUCCESS('LIBRIO Admin account created successfully!')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('LIBRIO Admin account updated successfully!')
            )

        self.stdout.write('Username: admin')
        self.stdout.write('Email: admin.librio@gmail.com')