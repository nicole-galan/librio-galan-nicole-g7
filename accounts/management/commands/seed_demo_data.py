from django.core.management.base import BaseCommand

from accounts.models import User
from books.models import Book, Note


DEMO_BOOKS = [
    {
        'title': 'Pride and Prejudice',
        'author': 'Jane Austen',
        'description': 'A witty novel about manners, family and love in Regency England.',
        'notes': [
            ('Favourite line', 'Elizabeth\'s first meeting with Mr. Darcy sets the tone for the whole story.'),
            ('Themes', 'Pride, class and first impressions.'),
        ],
    },
    {
        'title': 'The Hobbit',
        'author': 'J. R. R. Tolkien',
        'description': 'Bilbo Baggins leaves his quiet home to join a company of dwarves on a dangerous quest.',
        'notes': [
            ('Riddles in the Dark', 'The Gollum chapter is the best part of the book.'),
        ],
    },
    {
        'title': 'To Kill a Mockingbird',
        'author': 'Harper Lee',
        'description': 'A young girl watches her father defend a man falsely accused in a small Southern town.',
        'notes': [],
    },
    {
        'title': 'Atomic Habits',
        'author': 'James Clear',
        'description': 'Practical ideas for building good habits and breaking bad ones through small changes.',
        'notes': [
            ('Key idea', 'Small improvements of one percent a day add up over time.'),
        ],
    },
    {
        'title': 'The Little Prince',
        'author': 'Antoine de Saint-Exupery',
        'description': 'A pilot stranded in the desert meets a young prince who has travelled from a tiny planet.',
        'notes': [],
    },
]


class Command(BaseCommand):
    help = 'Create the demo Reader account with sample books and notes (safe to run many times)'

    def handle(self, *args, **options):

        # BUSINESS LOGIC: Create the demo Reader account if it does not exist yet.
        reader, created = User.objects.get_or_create(
            username='reader',
            defaults={
                'email': 'reader.librio@gmail.com',
                'role': User.Role.READER,
            }
        )

        if created:
            reader.set_password('reader00')
            reader.save()

        # BUSINESS LOGIC: Only add sample books when the Reader has none,
        # so running this on every deploy never creates duplicates.
        if reader.books.exists():
            self.stdout.write('Demo books already exist - nothing to add.')
            return

        for item in DEMO_BOOKS:
            book = Book.objects.create(
                user=reader,
                title=item['title'],
                author=item['author'],
                description=item['description'],
            )

            for title, content in item['notes']:
                Note.objects.create(book=book, title=title, content=content)

        self.stdout.write(self.style.SUCCESS(
            f'Demo Reader ready with {len(DEMO_BOOKS)} sample books.'
        ))
