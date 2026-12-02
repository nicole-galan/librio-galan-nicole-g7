
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    class Role(models.TextChoices):
        READER = 'READER', 'Reader'
        ADMIN = 'ADMIN', 'Admin'

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.READER
    )

    # BUSINESS LOGIC: Store the user's background music preference.
    music_enabled = models.BooleanField(default=True)

    def __str__(self):
        return self.username
