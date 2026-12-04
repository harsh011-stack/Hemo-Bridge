# HemoBridge

Academic blood bank management demonstration using Django and SQLite.

## Windows setup

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py test -v 2
python manage.py runserver
```

Visit http://127.0.0.1:8000/ and choose the appropriate account type. Use separate browser profiles for staff and hospital testing.

## Features

- User accounts, donor profiles, personal donation history and password management.
- Hospital accounts requiring staff verification before request submission.
- Staff dashboard, inventory, donor management, request approval and CSV reports.
- Approval reserves stock atomically; completion does not deduct it again.
- Donation history adds stock only when staff explicitly confirm clearance.
- Public aggregate inventory; missing stock is not assumed available.

## Data and security

Use fictional records only. Never commit SQLite databases, passwords, real patient or donor information. Back up the local database before migrations. Legacy donor and hospital profiles require administrator-assisted account linking, not email-based automatic claims.

Local settings default to development mode. For deployment set HEMOBRIDGE_DEBUG=0, HEMOBRIDGE_SECRET_KEY to a new random secret, and HEMOBRIDGE_ALLOWED_HOSTS to your host names. Configure HTTPS, a production WSGI/ASGI server, static file hosting (collectstatic), backups and access controls. Run python manage.py check --deploy. Rotate any previously exposed secret; changing it invalidates existing sessions. Review Git history for sensitive data.

This is not a clinically validated blood bank product. The 90-day donation interval is illustrative only. Real deployment requires clinical screening, regulatory review, audit trails, security review, operational monitoring and appropriate database infrastructure.

## Verification

Run python manage.py check, python manage.py makemigrations --check --dry-run and python manage.py test -v 2 before merging. Test all three roles manually, including denied access and request completion. 

## Account recovery

User and hospital sign-in pages provide password and username recovery. Local development prints recovery emails in the server terminal. Password links expire after 30 minutes. New hospital accounts copy their registered email to the linked authentication account. For older hospital accounts with blank authentication emails, an administrator must verify ownership and set the correct email on the linked Django user. Do not automatically trust unverified historical addresses. Before public deployment configure SMTP using HEMOBRIDGE_EMAIL_HOST, HEMOBRIDGE_EMAIL_PORT, HEMOBRIDGE_EMAIL_USER, HEMOBRIDGE_EMAIL_PASSWORD and HEMOBRIDGE_FROM_EMAIL, and add recovery rate limiting and email verification.
