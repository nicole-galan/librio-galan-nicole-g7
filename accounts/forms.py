from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        error_messages={
            'required': 'Please enter your email address.',
            'invalid': 'Enter a valid email address, for example name@example.com.',
        },
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    # ISS-01: reject a username that already exists (case-insensitive).
    def clean_username(self):
        username = (self.cleaned_data.get('username') or '').strip()

        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                'This username is already taken. Please choose a different one.',
                code='duplicate_username',
            )

        return username

    # ISS-02: reject an invalid email (format is checked by EmailField)
    # and an email that is already used by another account.
    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'An account with this email address already exists.',
                code='duplicate_email',
            )

        return email

    # ISS-03: Password and Confirm Password must match.
    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError(
                'Password and Confirm Password do not match.',
                code='password_mismatch',
            )

        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.READER

        if commit:
            user.save()

        return user


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
