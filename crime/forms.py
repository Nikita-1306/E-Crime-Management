from django import forms
from .models import Complaint, ChargeSheet
from crime.models import Complaint
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth import get_user_model
User = get_user_model()
from django.db import IntegrityError, transaction
import re

GENDER_CHOICES = [
    ('Male', 'Male'),
    ('Female', 'Female'),
    ('Other', 'Other'),
]

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your email'
    }))
    gender = forms.ChoiceField(choices=GENDER_CHOICES, widget=forms.Select(attrs={
        'class': 'form-control'
    }))
    ROLE_CHOICES = [
        ('0', 'Complainer'),
        ('1', 'Police'),
        ('2', 'SuperAdmin'),
    ]
    role = forms.ChoiceField(choices=ROLE_CHOICES, widget=forms.RadioSelect)

    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'})
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm password'})
    )

    class Meta:
        model = User
        # gender is not on User; only include actual User fields here
        fields = ['username', 'email', 'gender','role', 'password1', 'password2']
        help_texts = {
            'username': None,
            'password1': None,
            'password2': None,
            'email': None,
            'gender': None
        }

    def __init__(self, *args, **kwargs):
        super(SignUpForm, self).__init__(*args, **kwargs)

        # Password guidance
        self.fields['password1'].help_text = (
            "Your password:\n"
            "• Must be at least 8 characters long\n"
            "• Cannot be entirely numeric\n"
            "• Cannot be too similar to your other personal information\n"
            "• Cannot be a commonly used password"
        )
        self.fields['password2'].help_text = 'Enter the same password as above, for verification.'

        # Add Bootstrap classes
        for fname in ['username', 'email', 'gender', 'password1', 'password2']:
            if fname in self.fields:
                self.fields[fname].widget.attrs['class'] = 'form-control'

        self.fields['username'].label = 'Full name'

    def clean_username(self):
        raw = self.cleaned_data.get('username', '') or ''
        username = re.sub(r"\s+", "_", raw.strip())
        username = re.sub(r"[^A-Za-z0-9@.+\-_]", "", username)
        if not username:
            raise forms.ValidationError("Enter a valid username (letters, digits and @/./+/-/_ only).")

        base = username
        counter = 0
        while User.objects.filter(username=username).exists():
            counter += 1
            username = f"{base}_{counter}"

        return username

    def save(self, commit=True):
        # Prepare user instance without committing yet
        user = super(SignUpForm, self).save(commit=False)
        user.email = self.cleaned_data.get('email', '')
        desired_username = self.cleaned_data.get('username') or ''

        # Try to save the user, retrying if a UNIQUE constraint race occurs.
        base = desired_username
        attempt = 0
        unique_username = base
        max_attempts = 5
        while True:
            try:
                user.username = unique_username
                if commit:
                    # Atomic block to reduce race window
                    with transaction.atomic():
                        user.save()
                else:
                    # If not committing, just return the unsaved instance
                    return user
                break
            except IntegrityError:
                attempt += 1
                if attempt >= max_attempts:
                    # Re-raise after a few attempts
                    raise
                # append suffix and retry
                unique_username = f"{base}_{attempt}"

        return user

class ComplaintForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ['crime_category','crime_type','title','description','location','attachment']


class ChargeSheetForm(forms.ModelForm):
    class Meta:
        model = ChargeSheet
        fields = ['file','notes']

class SuperAdminUpdateForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ['status', 'assigned_to', 'admin_notes', 'police_notes']


class PoliceUpdateForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ['status', 'police_notes']

# class StatusUpdateForm(forms.ModelForm):
#     class Meta:
#         model = Complaint
#         fields = ['status', 'assigned_to', 'police_notes', 'admin_notes']

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         self.fields['assigned_to'].queryset = User.objects.filter(profile__role='1')