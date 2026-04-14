from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, get_user_model, logout
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import HttpResponse
from django.contrib import messages
from django.db import connection
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.hashers import make_password
import csv
from django.utils import timezone
from django.db import OperationalError
from django.urls import reverse_lazy, reverse
from django.views import generic
from .models import Complaint, CrimeType, Profile, ChargeSheet, ComplaintHistory, User
from .forms import ComplaintForm, PoliceUpdateForm, SignUpForm, ChargeSheetForm, SuperAdminUpdateForm
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from django.core.files.base import File
import os
from django.conf import settings
from io import BytesIO
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from xhtml2pdf import pisa
from django.template.loader import render_to_string

# new_hash = make_password("Superdmin@123")   # choose your new password
# print(new_hash)

class HomeView(generic.ListView):
    model = Complaint
    template_name = 'crime/home.html'
    context_object_name = 'complaints'
    paginate_by = 20

    def get_queryset(self):
        return Complaint.objects.order_by('-date_reported')


class ComplaintCreateView(LoginRequiredMixin, generic.CreateView):
    model = Complaint
    form_class = ComplaintForm
    template_name = 'crime/complaint_form.html'

    def form_valid(self, form):
        form.instance.complainer = self.request.user
        messages.success(self.request, "Complaint filed successfully!")
        return super().form_valid(form)

    def get_success_url(self):
        # Redirect user to their home page after filing complaint
        return reverse('user_home')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['online_crimes'] = [
            'Cybercrime', 'Online Fraud', 'Phishing',
            'Identity Theft', 'Hacking', 'Online Harassment'
        ]
        context['offline_crimes'] = [
            'Theft', 'Assault', 'Kidnapping',
            'Murder', 'Vandalism', 'Domestic Violence', 'Drug Possession'
        ]
        return context


    def get_context_data(self, **kwargs):
        """
        Add context for dynamic dropdowns (online/offline crimes)
        so that the template JS can use them.
        """
        context = super().get_context_data(**kwargs)
        context['online_crimes'] = [
            'Cybercrime', 'Online Fraud', 'Phishing',
            'Identity Theft', 'Hacking', 'Online Harassment'
        ]
        context['offline_crimes'] = [
            'Theft', 'Assault', 'Kidnapping',
            'Murder', 'Vandalism', 'Domestic Violence', 'Drug Possession'
        ]
        return context


class ComplaintUpdateView(LoginRequiredMixin, generic.UpdateView):
    model = Complaint
    form_class = ComplaintForm
    template_name = 'crime/complaint_form.html'
    success_url = reverse_lazy('home')

    def get_queryset(self):
        return Complaint.objects.filter(complainer=self.request.user)


class ComplaintDeleteView(LoginRequiredMixin, generic.DeleteView):
    model = Complaint
    template_name = 'crime/complaint_confirm_delete.html'
    success_url = reverse_lazy('home')

    def get_queryset(self):
        return Complaint.objects.filter(complainer=self.request.user)


class ComplaintDetailView(generic.DetailView):
    model = Complaint
    template_name = 'crime/complaint_detail.html'


def signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=True)
            role = request.POST.get('role', '0')  # default 0 = Complainer
            gender = form.cleaned_data.get('gender')
            # ensure profile exists or create
            profile, created = Profile.objects.get_or_create(user=user)
            profile.role = role
            profile.gender = {'Male': 'M', 'Female': 'F', 'Other': 'O'}.get(gender, None)
            profile.save()

            messages.success(request, "Registration successful!")
            return render(request, 'registration/registration_success.html')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = SignUpForm()

    return render(request, 'registration/signup.html', {'form': form})


class PoliceRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        try:
            return self.request.user.is_authenticated and self.request.user.profile.role == '1'
        except Profile.DoesNotExist:
            return False

    def handle_no_permission(self):
        return redirect('home')


class PoliceDashboard(PoliceRequiredMixin, LoginRequiredMixin, generic.ListView):
    model = Complaint
    template_name = 'crime/police_dashboard.html'
    context_object_name = 'complaints'

    def get_queryset(self):
        """Show only complaints assigned to the logged-in police officer."""
        user = self.request.user
        try:
            role = user.profile.role
        except Profile.DoesNotExist:
            return Complaint.objects.none()  # no profile → no data

        if role == '1':  # Police role
            return Complaint.objects.filter(
                assigned_to_id=user.id  # only complaints assigned to this officer
            ).order_by('-date_reported')
        else:
            return Complaint.objects.none()
class HeadquarterDashboard(LoginRequiredMixin, generic.ListView):
    model = Complaint
    template_name = 'crime/headquarter_dashboard.html'
    context_object_name = 'complaints'

    def get_queryset(self):
        # Prefetch assigned_to user details for efficiency
        return Complaint.objects.select_related('complainer', 'assigned_to').order_by('-date_reported')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add extra data showing assigned_to username in context
        complaints = []
        for c in context['complaints']:
            complaints.append({
                'id': c.id,
                'title': c.title,
                'status': c.status,
                'complainer': c.complainer.username if c.complainer else None,
                'assigned_to': c.assigned_to.username if c.assigned_to else 'Unassigned',
                'date_reported': c.date_reported,
            })

        context['complaints'] = complaints
        return context


def update_status(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)

    # Select form based on role
    if request.user.profile.role == '2':  # SuperAdmin
        FormClass = SuperAdminUpdateForm
    else:  # Police
        FormClass = PoliceUpdateForm

    if request.method == 'POST':
        form = FormClass(request.POST, instance=complaint)

        if form.is_valid():
            old_status = complaint.status

            obj = form.save(commit=False)

            # Police should NOT be allowed to change assigned_to
            if request.user.profile.role != '2':
                obj.assigned_to = complaint.assigned_to

            obj.save()

            ComplaintHistory.objects.create(
                complaint=obj,
                changed_by=request.user,
                from_status=old_status,
                to_status=obj.status,
                note=obj.police_notes or obj.admin_notes
            )

            messages.success(request, "Status updated successfully!")
            return redirect('complaint_detail', pk=complaint.pk)

        else:
            messages.error(request, "Please correct the errors.")
    else:
        form = FormClass(instance=complaint)

    return render(request, 'crime/update_status.html', {
        'form': form,
        'complaint': complaint
    })

# def update_status(request, pk):
#     complaint = get_object_or_404(Complaint, pk=pk)

#     # Initialize form
#     if request.method == 'POST':
#         form = StatusUpdateForm(request.POST, instance=complaint)
#         if form.is_valid():
#             old = complaint.status
#             obj = form.save(commit=False)

#             # Preserve assigned_to if not changed
#             if form.cleaned_data.get('assigned_to') is not None:
#                 obj.assigned_to = form.cleaned_data['assigned_to']
#             else:
#                 obj.assigned_to = complaint.assigned_to  # keep old value

#             obj.save()

#             ComplaintHistory.objects.create(
#                 complaint=obj,
#                 changed_by=request.user,
#                 from_status=old,
#                 to_status=obj.status,
#                 note=obj.police_notes or obj.admin_notes
#             )
#             # old = complaint.status
#             # obj = form.save(commit=False)

#             # if 'assigned_to' in form.cleaned_data:
#             #     obj.assigned_to = form.cleaned_data['assigned_to']
#             # if 'admin_notes' in form.cleaned_data:
#             #     obj.admin_notes = form.cleaned_data['admin_notes']
#             # if 'police_notes' in form.cleaned_data:
#             #     obj.police_notes = form.cleaned_data['police_notes']

#             # obj.save()

#             # ComplaintHistory.objects.create(
#             #     complaint=obj,
#             #     changed_by=request.user,
#             #     from_status=old,
#             #     to_status=obj.status,
#             #     note=obj.police_notes or obj.admin_notes
#             # )
#             messages.success(request, "Status updated successfully!")
#             return redirect('complaint_detail', pk=complaint.pk)
#         else:
#             messages.error(request, "Please correct the errors below.")
#     else:
#         form = StatusUpdateForm(instance=complaint)
#     return render(request, 'crime/update_status.html', {'form': form, 'complaint': complaint})


def upload_chargesheet(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)

    # Initialize form
    if request.method == 'POST':
        form = ChargeSheetForm(request.POST, request.FILES)
        if form.is_valid():
            chargesheet, created = ChargeSheet.objects.get_or_create(complaint=complaint)
            chargesheet.file = form.cleaned_data['file']
            chargesheet.notes = form.cleaned_data.get('notes', '')
            chargesheet.uploaded_by = request.user
            chargesheet.save()

            messages.success(request, "Chargesheet uploaded successfully!")
            return redirect('police_dashboard')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ChargeSheetForm()

    # Always render update_status.html
    return render(request, 'crime/upload_chargesheet.html', {'form': form, 'complaint': complaint})

def generate_chargesheet(request, pk):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Table, TableStyle, Image, Spacer
    )
    from reportlab.lib.styles import getSampleStyleSheet
    from io import BytesIO
    from django.core.files.base import File
    from django.utils import timezone
    import os

    complaint = get_object_or_404(Complaint, pk=pk)

    # PDF setup
    buffer = BytesIO()
    filename = f"chargesheet_{complaint.id}.pdf"
    pdf_path = os.path.join(settings.MEDIA_ROOT, 'chargesheets', filename)
    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)

    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    # --- Add Police Logo (stored in MEDIA_ROOT/logo.png) ---
    logo_path = os.path.join(settings.MEDIA_ROOT, 'logo.png')
    if os.path.exists(logo_path):
        logo = Image(logo_path, width=80, height=80)
        logo.hAlign = 'CENTER'
        elements.append(logo)

    # --- Header ---
    elements.append(Paragraph("<b><font size=16>GOVERNMENT OF INDIA</font></b>", styles['Title']))
    elements.append(Paragraph("<b>Cyber Crime Investigation Department</b>", styles['Title']))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph("<b>OFFICIAL CHARGESHEET</b>", styles['Heading2']))
    elements.append(Paragraph(f"Date Generated: {timezone.now().strftime('%d-%m-%Y %H:%M')}", styles['Normal']))
    elements.append(Spacer(1, 20))

    # --- Complainant Information Table ---
    complainant_data = [
        ['Name', complaint.complainer.username],
        ['Location', complaint.location or 'N/A'],
        ['Date Reported', complaint.date_reported.strftime('%d-%m-%Y')],
    ]
    t1 = Table(complainant_data, colWidths=[150, 350])
    t1.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(Paragraph("<b>Complainant Information</b>", styles['Heading3']))
    elements.append(t1)
    elements.append(Spacer(1, 12))

    # --- Crime Details Table ---
    crime_data = [
        ['Crime Type', str(complaint.crime_type)],
        ['Crime Category', getattr(complaint, 'crime_category', 'N/A')],
        ['Status', complaint.status],
        ['Description', complaint.description or 'No Description Provided'],
    ]
    t2 = Table(crime_data, colWidths=[150, 350])
    t2.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(Paragraph("<b>Crime Details</b>", styles['Heading3']))
    elements.append(t2)
    elements.append(Spacer(1, 12))

    # --- Officer Details Table ---
    officer_name = request.user.username if request.user else "Unknown"
    officer_data = [
        ['Investigating Officer', officer_name],
        ['Assigned Date', complaint.date_reported.strftime('%d-%m-%Y')],
    ]
    t3 = Table(officer_data, colWidths=[150, 350])
    t3.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(Paragraph("<b>Officer Details</b>", styles['Heading3']))
    elements.append(t3)
    elements.append(Spacer(1, 20))

    # --- Footer / Signature ---
    elements.append(Spacer(1, 20))
    elements.append(Paragraph("<b>Digital Signature:</b> __________________________", styles['Normal']))
    elements.append(Paragraph("<i>This document is system-generated and does not require a physical signature.</i>", styles['Italic']))

    # --- Build PDF ---
    doc.build(elements)

    # Save PDF to ChargeSheet model
    buffer.seek(0)
    chargesheet, created = ChargeSheet.objects.get_or_create(complaint=complaint)
    chargesheet.file.save(filename, File(buffer))
    chargesheet.uploaded_by = request.user
    chargesheet.notes = f"Chargesheet generated on {timezone.now().strftime('%b %d, %Y at %I:%M %p')}"
    chargesheet.save()

    messages.success(request, "Stylish Chargesheet generated successfully!")
    return redirect('police_dashboard')


def export_csv(request):
    if not (request.user.is_staff or getattr(request.user, 'profile', None)
            and request.user.profile.role in ['police', 'admin']):
        return redirect('home')

    qs = Complaint.objects.all().order_by('-date_reported')

    start = request.GET.get('start')
    end = request.GET.get('end')

    if start:
        qs = qs.filter(date_reported__gte=start)
    if end:
        qs = qs.filter(date_reported__lte=end)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = (
        'attachment; filename="complaints_export_{}.csv"'.format(
            timezone.now().strftime('%Y%m%d%H%M%S'))
    )
    writer = csv.writer(response)
    writer.writerow(['ID', 'Title', 'Type', 'Complainer', 'Assigned To', 'Status', 'Date Reported', 'Location'])
    for c in qs:
        writer.writerow([
            c.id,
            c.title,
            c.crime_type.name if c.crime_type else '',
            c.complainer.username,
            c.assigned_to.username if c.assigned_to else '',
            c.status,
            c.date_reported,
            c.location
        ])
    return response


def report_view(request):
    if not (request.user.is_staff or getattr(request.user, 'profile', None)
            and request.user.profile.role in ['police', 'admin']):
        return redirect('home')

    qs = Complaint.objects.all().order_by('-date_reported')[:200]
    return render(request, 'crime/report.html', {'complaints': qs})

def register(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            # manually set role & gender in Profile
            role = request.POST.get('role', '0')
            gender = form.cleaned_data.get('gender')
            # ensure profile exists or create
            profile, created = Profile.objects.get_or_create(user=user)
            profile.role = role
            profile.gender = {'Male': 'M', 'Female': 'F', 'Other': 'O'}.get(gender, None)
            profile.save()

            return redirect('login')
    else:
        form = SignUpForm()
    return render(request, 'signup.html', {'form': form})


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login
from django.contrib import messages
from .models import Complaint


from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.shortcuts import render, redirect
from .models import User, Profile


def user_login(request):
    if request.method == 'POST':
        email_or_username = request.POST.get('username')
        password = request.POST.get('password')

        # Try to find user by username or email
        try:
            user_obj = User.objects.get(username=email_or_username)
        except User.DoesNotExist:
            try:
                user_obj = User.objects.get(email=email_or_username)
            except User.DoesNotExist:
                messages.error(request, "User not found.")
                return render(request, 'registration/login.html')

        user = authenticate(request, username=user_obj.username, password=password)

        if user is not None:
            login(request, user)
            request.GET._mutable = True
            request.GET.pop('next', None)

            try:
                role = user.profile.role  # ✅ Access role from Profile model
            except Profile.DoesNotExist:
                messages.error(request, "No profile found for this user.")
                return redirect('login')

            # ✅ Route user based on role
            if role == '1':
                return redirect('police_dashboard')
            elif role == '0':
                return redirect('user_home')
            elif role == '2':
                return redirect('headquarter_dashboard')
            else:
                messages.error(request, "Invalid role assigned.")
                return redirect('login')

        else:
            messages.error(request, "Invalid username or password.")
            return render(request, 'registration/login.html')

    return render(request, 'registration/login.html')




def user_logout(request):
    """Logs out the current user and redirects to login page."""
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('home')

@login_required
def add_complaint(request):
    if request.method == "POST":
        title = request.POST.get("title")
        type_of_crime = request.POST.get("type_of_crime")
        date_of_crime = request.POST.get("date_of_crime")
        location = request.POST.get("location")
        description = request.POST.get("description")
        image = request.FILES.get("image")

        Complaint.objects.create(
            user=request.user,
            title=title,
            type_of_crime=type_of_crime,
            date_of_crime=date_of_crime,
            location=location,
            description=description,
            image=image,
            status="registered",
            created_at=timezone.now()
        )
        messages.success(request, "Your complaint has been filed successfully!")
        return redirect("user_home")  # redirect to home after successful complaint

    return render(request, "crime/complaint_form.html")

def user_home(request):
    user = request.user

    # Safely get the user's role
    try:
        role = user.profile.role
    except Profile.DoesNotExist:
        role = None

    # Role-based filtering logic
    if role == '0':  # Complainer
        user_complaints = Complaint.objects.filter(complainer_id=user.id).order_by('-id')
    elif role == '1':  # Police
        user_complaints = Complaint.objects.filter(assigned_to_id=user.id).order_by('-id')
    elif role == '2':  # Admin / Headquarter
        user_complaints = Complaint.objects.all().order_by('-id')
    else:
        # Fallback — no valid role
        user_complaints = Complaint.objects.none()

    return render(request, 'crime/user_home.html', {'complaints': user_complaints})


def complaint_pdf(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)

    html = render_to_string("crime/complaint_pdf.html", {"object": complaint})

    response = HttpResponse(content_type="application/pdf")
    response['Content-Disposition'] = f'attachment; filename="complaint_{pk}.pdf"'

    pisa_status = pisa.CreatePDF(html, dest=response)

    if pisa_status.err:
        return HttpResponse("Error generating PDF")

    return response