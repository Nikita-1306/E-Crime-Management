# crime/models.py
from django.db import models
from django.contrib.auth.models import User, AbstractUser
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
# --- CUSTOM USER: must be defined first in this file ---

# class User(AbstractUser):
#     ROLE_CHOICES = (
#         ('0', 'Complainer'),
#         ('1', 'Police'),
#     )
#     role = models.CharField(max_length=1, choices=ROLE_CHOICES, default='0')

class CrimeType(models.Model):
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Profile(models.Model):
    ROLE_CHOICES = [
        ('0', 'Complainer'),
        ('1', 'Police'),
        ('2', 'Super Admin'),
    ]

    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=2, choices=ROLE_CHOICES, default='0')
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"



class Complaint(models.Model):
    CRIME_CATEGORY_CHOICES = [
        ('Online', 'Online'),
        ('Offline', 'Offline'),
    ]

    STATUS_CHOICES = [
        ('registered','Registered'),
        ('assigned','Assigned'),
        ('in_progress','In Progress'),
        ('resolved','Resolved'),
        ('closed','Closed')
    ]

    complainer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='complaints', null=True, blank=True)
    crime_category = models.CharField(max_length=20, choices=CRIME_CATEGORY_CHOICES, default='Offline')
    crime_type = models.CharField(max_length=50, default='Theft')   # simple CharField
    title = models.CharField(max_length=255)
    description = models.TextField()
    date_reported = models.DateField(auto_now_add=True)
    location = models.CharField(max_length=255, blank=True)
    attachment = models.ImageField(upload_to='complaint_images/', blank=True, null=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='registered')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_complaints')
    admin_notes = models.TextField(blank=True)
    police_notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.title} - {self.complainer.username}"


class ChargeSheet(models.Model):
    complaint = models.OneToOneField(Complaint, on_delete=models.CASCADE, related_name='chargesheet', null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    file = models.FileField(upload_to='chargesheets/')
    notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"ChargeSheet for {self.complaint.title if self.complaint else 'N/A'}"


class ComplaintHistory(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='history')
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    from_status = models.CharField(max_length=50, blank=True)
    to_status = models.CharField(max_length=50, blank=True)
    note = models.TextField(blank=True)

    def __str__(self):
        return f"History {self.complaint.id} @ {self.timestamp}"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        # create only if doesn't exist
        Profile.objects.get_or_create(user=instance)
