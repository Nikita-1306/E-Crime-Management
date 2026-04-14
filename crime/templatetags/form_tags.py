from django import forms
from django import template
from django.contrib.auth.models import User
from crime.models import Complaint


register = template.Library()

@register.filter(name='addclass')
def addclass(field, css):
    return field.as_widget(attrs={'class': css})


