from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from . import resetApi
urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('register/', views.register, name='register'),
    path('complaint/add/', views.ComplaintCreateView.as_view(), name='complaint_add'),
    path('complaint/<int:pk>/', views.ComplaintDetailView.as_view(), name='complaint_detail'),
    path('complaint/<int:pk>/edit/', views.ComplaintUpdateView.as_view(), name='complaint_edit'),
    path('complaint/<int:pk>/delete/', views.ComplaintDeleteView.as_view(), name='complaint_delete'),
    path('complaint/<int:pk>/update_status/', views.update_status, name='update_status'),
    path('complaint/<int:pk>/upload_chargesheet/', views.upload_chargesheet, name='upload_chargesheet'),
    path('signup/', views.signup, name='signup'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('police/dashboard/', views.PoliceDashboard.as_view(), name='police_dashboard'),
    path('headquarter/dashboard/', views.HeadquarterDashboard.as_view(), name='headquarter_dashboard'),
    path('export/csv/', views.export_csv, name='export_csv'),
    path('report/', views.report_view, name='report_view'),
    path('complaint_form/', views.ComplaintCreateView.as_view(), name='complaint_form'),
    # Password reset URLs
    path('password_reset/', auth_views.PasswordResetView.as_view(template_name='registration/password_reset_form.html'), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm.html'), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'), name='password_reset_complete'),
    path('upload-chargesheet/<int:pk>/', views.upload_chargesheet, name='upload_chargesheet'),
    path('generate-chargesheet/<int:pk>/', views.generate_chargesheet, name='generate_chargesheet'),
    path('user-home/', views.user_home, name='user_home'),
    path('add-complaint/', views.add_complaint, name='add_complaint'),
    path("complaint/<int:pk>/pdf/", views.complaint_pdf, name="complaint_pdf"),
    path("reset-password", resetApi.reset_password, name="reset_password"),

]
