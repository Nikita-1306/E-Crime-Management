# E-Crime Management System (Django) — Full Feature Port (Scaffold)

This is an expanded Django re-implementation scaffold of the PHP e-crime management system.

New/Implemented features:
- Role-based users: complainer (default), police, admin (Profile model)
- Police dashboard to see assigned and open complaints
- Update complaint status and assign complaints to police users
- ChargeSheet upload workflow (attach a file to a complaint)
- Complaint history tracking (status changes)
- Export complaints to CSV and printable HTML report
- Admin pages for all models
- Management command placeholder to import SQL dumps

Quick start (development):
1. Create & activate virtualenv
2. `pip install -r requirements.txt`
3. `python manage.py migrate`
4. `python manage.py createsuperuser` (create an admin user)
5. Optionally create police users in Django admin and set their Profile.role to 'police'
6. `python manage.py runserver`

Notes:
- This scaffold still needs tailoring to match exact PHP business logic (forms, field names, and workflows). I can continue porting any specific PHP pages/controllers from your uploaded ZIP into Django views/templates if you want — tell me which files to prioritize (e.g., `chargesheet.php`, `complainer_page.php`, `police_dashboard.php`, etc.).
