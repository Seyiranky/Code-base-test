# IshemaLink Security API

Security layer for IshemaLink logistics platform. Handles authentication, identity verification, role-based access control, data privacy, and audit logging for Rwanda's shipment tracking system.

## Features

- **Hybrid Authentication**: Session-based (web) + JWT (mobile API)
- **Identity Verification**: Rwanda NID validation, phone OTP, KYC levels
- **Data Privacy**: Field-level encryption, GDPR compliance, data export
- **RBAC**: 5 user roles with object-level permissions
- **Audit Logging**: Tracks all API access with IP and timestamps

## Quick Start

```bash
git clone https://github.com/ALU-BSE/adpy-26j-Seyiranky.git
cd adpy-26j-Seyiranky/ishemalink_security

python -m venv venv
source venv/bin/activate   Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
 Edit .env and set SECRET_KEY, ENCRYPTION_KEY

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver

Visit http://127.0.0.1:8000/api/docs/ for interactive API documentation.

Project Structure
ishemalink_security/
├── authentication/      Hybrid auth (Session + JWT)
├── identity/           KYC verification
├── privacy/            Encryption & GDPR
├── rbac/               Role-based permissions
├── audit/              Activity logging
├── security/           Django settings
└── manage.py

API Endpoints
Authentication
POST /api/auth/token/obtain/ - Get JWT tokens
POST /api/auth/token/refresh/ - Refresh access token
POST /api/auth/login/session/ - Session login (web)
POST /api/auth/logout/ - Logout
GET /api/auth/whoami/ - Current user info
Identity Verification
POST /api/identity/register/ - Create account
POST /api/identity/verify-otp/ - Verify phone with OTP
POST /api/identity/kyc/nid/ - Submit National ID
GET /api/identity/status/ - Check verification status
Privacy
GET /api/privacy/my-data/ - Export personal data
POST /api/privacy/anonymize/ - Delete account (GDPR)
GET /api/privacy/consent-history/ - View consents
RBAC
GET /api/rbac/roles/ - List available roles
POST /api/rbac/assign/ - Assign role (admin only)
GET /api/rbac/history/ - Role change history
Audit
GET /api/compliance/audit-logs/ - View activity logs (admin)

Configuration

Create .env file:
SECRET_KEY=your-secret-key-here
DEBUG=True
ENCRYPTION_KEY=your-fernet-key-here
ALLOWED_HOSTS=localhost,127.0.0.1

Generate encryption key:

from cryptography.fernet import Fernet
print(Fernet.generate_key().decode())

Security Features:

Rate Limiting:

Login: 5 attempts per 5 minutes
Anonymous API: 100 requests/hour
Authenticated API: 1,000 requests/hour
Token Lifetimes

Access Token: 15 minutes
Refresh Token: 24 hours
Data Encryption

National ID numbers encrypted with Fernet (AES-128 CBC + HMAC) before storage.

User Roles:

Customer - Create and track shipments
Agent - Manage sector shipments
Driver - Update delivery status
Admin - Full system access
Gov Official - Read-only oversight

Testing:
python manage.py test

python manage.py test authentication
python manage.py test identity
python manage.py test rbac

Production Deployment:


Database
Switch from SQLite to PostgreSQL:

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'ishemalink_security',
        'USER': 'ishemalink',
        'PASSWORD': 'your-password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

Caching
Use Redis for production:

CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
    }
}

Security Settings
DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com']
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000

Technology Stack:
Django 5.1.15
Django REST Framework 3.16.1
djangorestframework-simplejwt 5.3.0
cryptography 41.0+
drf-spectacular 0.27.0
Redis (production)
PostgreSQL (production)

Documentation
API Docs: http://127.0.0.1:8000/api/docs/ (Swagger UI)

Troubleshooting
ENCRYPTION_KEY not configured
Generate a key:

from cryptography.fernet import Fernet
print(Fernet.generate_key().decode())

Add to .env file.

Rate limiting not working in development
Rate limiting is disabled when DEBUG=True. Set DEBUG=False or configure Redis cache.

OTP codes not expiring
OTP codes expire after 5 minutes. Check that CACHES is configured properly.

Tests failing
Make sure migrations are up to date:
python manage.py migrate
python manage.py test


Author
Seyi Adebayo - ALU Software Engineering

GitHub: https://github.com/ALU-BSE/adpy-26j-Seyiranky
Email: seyi.adebayo@alustudent.com

