from django.contrib import admin
from .models import CrimeType, Profile, Complaint, ChargeSheet, ComplaintHistory

# admin.site.register(User)
admin.site.register(CrimeType)
admin.site.register(Profile)
admin.site.register(Complaint)
admin.site.register(ChargeSheet)
admin.site.register(ComplaintHistory)
