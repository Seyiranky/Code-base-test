# IshemaLink Security API - Technical Documentation

**Version:** 1.0  
**Base URL:** `http://127.0.0.1:8000` (development) | `https://api.ishemalink.rw` (production)  
**Last Updated:** February 9, 2026

--- ## Table of Contents

- [Authentication](#authentication)
- [Endpoint Reference](#endpoint-reference)
  - [Authentication Endpoints](#1-authentication-endpoints)
  - [Identity Verification Endpoints](#2-identity-verification-endpoints)
  - [Privacy & Data Endpoints](#3-privacy--data-endpoints)
  - [RBAC Endpoints](#4-rbac-endpoints)
  - [Audit Endpoints](#5-audit-endpoints)
- [Error Codes](#error-codes)
- [Rate Limiting](#rate-limiting)
- [Webhooks](#webhooks)

--- ## Authentication

### Access Methods

IshemaLink Security API supports **two authentication methods**:

#### 1. JWT Tokens (Recommended for API clients)

```bash
# Obtain tokens
POST /api/auth/token/obtain/
{
  "username": "john_doe",
  "password": "SecurePass123!"
}

# Response
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",  # Valid for 15 minutes
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...", # Valid for 24 hours
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "user_type": "CUSTOMER",
    "kyc_level": 2
  }
}

# Use access token in requests
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

#### 2. Session Authentication (For web applications)

```bash
# Login
POST /api/auth/session/login/
{
  "username": "john_doe",
  "password": "SecurePass123!"
}

# Cookies automatically set
Set-Cookie: sessionid=abc123...; HttpOnly; Secure
Set-Cookie: csrftoken=xyz789...; Secure

# Include CSRF token in subsequent requests
X-CSRFToken: xyz789...
```

### Token Lifecycle

```
┌─────────────────────────────────────────────────────────┐
│                    Token Lifecycle                       │
└─────────────────────────────────────────────────────────┘

1. LOGIN → Obtain access (15 min) + refresh (24h) tokens
              │
              ▼
2. API CALLS → Use access token in Authorization header
              │
              ▼
3. AFTER 15 MIN → Access token expires
              │
              ▼
4. REFRESH → POST /api/auth/token/refresh/
              │
              ▼
5. NEW ACCESS TOKEN → Old refresh token blacklisted
              │
              ▼
6. LOGOUT → POST /api/auth/token/blacklist/
              │
              ▼
7. ALL TOKENS INVALID → Must re-login
```

--- ## Endpoint Reference

### 1. Authentication Endpoints

#### 1.1 Register User

**Endpoint:** `POST /api/auth/register/`  
**Authentication:** None (public)  
**Rate Limit:** 10 requests/hour per IP

**Request Body:**
```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "SecurePass123!",
  "first_name": "John",
  "last_name": "Doe",
  "phone_number": "+250788123456"
}
```

**Validation Rules:**
- Username: 3-30 characters, alphanumeric + underscore
- Email: Valid email format
- Password: Minimum 8 characters, 1 uppercase, 1 lowercase, 1 digit
- Phone: Rwanda format (+250 followed by 9 digits)

**Success Response (201 Created):**
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "phone_number": "+250788123456",
  "user_type": "CUSTOMER",
  "is_verified": false,
  "kyc_level": 1,
  "created_at": "2026-02-09T10:30:00Z"
}
```

**Error Responses:**
```json
// 400 Bad Request - Validation error
{
  "username": ["User with this username already exists."],
  "password": ["Password must contain at least 8 characters."]
}

// 429 Too Many Requests
{
  "detail": "Request was throttled. Expected available in 3600 seconds."
}
```

--- #### 1.2 Login (Obtain JWT Tokens)

**Endpoint:** `POST /api/auth/token/obtain/`  
**Authentication:** None  
**Rate Limit:** 5 attempts per 5 minutes per IP

**Request Body:**
```json
{
  "username": "john_doe",
  "password": "SecurePass123!"
}
```

**Success Response (200 OK):**
```json
{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "user_type": "CUSTOMER",
    "kyc_level": 2,
    "is_verified": true
  }
}
```

**Error Responses:**
```json
// 401 Unauthorized - Invalid credentials
{
  "detail": "No active account found with the given credentials"
}

// 429 Too Many Requests - Account locked
{
  "detail": "Account temporarily locked. Try again in 5 minutes."
}
```

--- #### 1.3 Refresh Access Token

**Endpoint:** `POST /api/auth/token/refresh/`  
**Authentication:** None  
**Rate Limit:** 100 requests/hour

**Request Body:**
```json
{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

**Success Response (200 OK):**
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",  // New access token
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."  // New refresh token (old one blacklisted)
}
```

**Error Responses:**
```json
// 401 Unauthorized - Invalid or blacklisted token
{
  "detail": "Token is invalid or expired",
  "code": "token_not_valid"
}
```

--- #### 1.4 Logout (Blacklist Token)

**Endpoint:** `POST /api/auth/token/blacklist/`  
**Authentication:** Required (JWT)  
**Rate Limit:** 10 requests/hour

**Request Body:**
```json
{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

**Success Response (200 OK):**
```json
{
  "detail": "Token successfully blacklisted"
}
```

--- #### 1.5 Request Password Reset

**Endpoint:** `POST /api/auth/password-reset/`  
**Authentication:** None  
**Rate Limit:** 3 requests/hour per email

**Request Body:**
```json
{
  "email": "john@example.com"
}
```

**Success Response (200 OK):**
```json
{
  "detail": "Password reset email sent. Check your inbox."
}
```

--- #### 1.6 Confirm Password Reset

**Endpoint:** `POST /api/auth/password-reset-confirm/`  
**Authentication:** None

**Request Body:**
```json
{
  "token": "abc123xyz789...",  // From email link
  "new_password": "NewSecurePass456!"
}
```

**Success Response (200 OK):**
```json
{
  "detail": "Password successfully reset. You can now login."
}
```

--- ### 2. Identity Verification Endpoints

#### 2.1 Submit National ID (NID)

**Endpoint:** `POST /api/identity/nid/submit/`  
**Authentication:** Required  
**Rate Limit:** 5 requests/day

**Request Body:**
```json
{
  "national_id": "1199512345678901",  // 16-digit Rwanda NID
  "date_of_birth": "1995-01-01"
}
```

**Validation:**
- NID format: 1 (gender) + 1995 (birth year) + 12345678901 (sequential)
- Luhn algorithm checksum validation
- Date of birth must match NID year

**Success Response (200 OK):**
```json
{
  "detail": "National ID submitted for verification",
  "kyc_level": 2,
  "verification_status": "PENDING"
}
```

**Error Responses:**
```json
// 400 Bad Request - Invalid NID
{
  "national_id": ["Invalid Rwanda National ID format"],
  "date_of_birth": ["Date of birth does not match NID"]
}
```

--- #### 2.2 Send Phone OTP

**Endpoint:** `POST /api/identity/phone/verify/`  
**Authentication:** Required  
**Rate Limit:** 3 requests/hour

**Request Body:**
```json
{
  "phone_number": "+250788123456"
}
```

**Success Response (200 OK):**
```json
{
  "detail": "OTP sent to +250788123456",
  "expires_in": 300  // seconds (5 minutes)
}
```

**Error Responses:**
```json
// 429 Too Many Requests
{
  "detail": "OTP request limit exceeded. Try again in 60 minutes."
}
```

--- #### 2.3 Confirm Phone OTP

**Endpoint:** `POST /api/identity/phone/confirm/`  
**Authentication:** Required  
**Rate Limit:** 10 requests/hour

**Request Body:**
```json
{
  "code": "123456"  // 6-digit OTP from SMS
}
```

**Success Response (200 OK):**
```json
{
  "detail": "Phone number verified successfully",
  "kyc_level": 2,
  "is_verified": true
}
```

**Error Responses:**
```json
// 400 Bad Request - Invalid OTP
{
  "detail": "Invalid or expired OTP code"
}

// 400 Bad Request - Expired
{
  "detail": "OTP expired. Request a new code."
}
```

--- #### 2.4 Check Verification Status

**Endpoint:** `GET /api/identity/status/`  
**Authentication:** Required

**Success Response (200 OK):**
```json
{
  "user_id": 1,
  "username": "john_doe",
  "is_verified": true,
  "kyc_level": 2,
  "verification_details": {
    "email_verified": true,
    "phone_verified": true,
    "nid_verified": true,
    "biometric_verified": false
  },
  "verified_at": "2026-02-09T11:00:00Z"
}
```

--- #### 2.5 Resend OTP

**Endpoint:** `POST /api/identity/otp/resend/`  
**Authentication:** Required  
**Rate Limit:** 3 requests/hour

**Request Body:**
```json
{
  "phone_number": "+250788123456"
}
```

**Success Response (200 OK):**
```json
{
  "detail": "New OTP sent to +250788123456"
}
```

--- #### 2.6 Submit Biometric (Stub)

**Endpoint:** `POST /api/identity/biometric/`  
**Authentication:** Required  
**Status:** Not yet implemented (returns 501)

**Request Body:**
```json
{
  "biometric_data": "base64_encoded_fingerprint_or_face_scan"
}
```

**Response (501 Not Implemented):**
```json
{
  "detail": "Biometric verification coming soon"
}
```

--- ### 3. Privacy & Data Endpoints

#### 3.1 Export Personal Data

**Endpoint:** `GET /api/privacy/my-data/`  
**Authentication:** Required  
**Rate Limit:** 5 requests/day  
**GDPR Compliance:** Article 15 (Right to data portability)

**Success Response (200 OK):**
```json
{
  "personal_info": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "phone_number": "+250788123456",
    "user_type": "CUSTOMER",
    "created_at": "2026-01-01T00:00:00Z"
  },
  "identity_verification": {
    "national_id": "1199512345678901",  // Decrypted for export
    "date_of_birth": "1995-01-01",
    "kyc_level": 2,
    "verified_at": "2026-02-09T11:00:00Z"
  },
  "otp_codes": [
    {
      "phone_number": "+250788123456",
      "created_at": "2026-02-09T10:00:00Z",
      "verified": true
    }
  ],
  "recovery_requests": [],
  "consents": [
    {
      "terms_version": "1.0",
      "accepted_at": "2026-01-01T00:00:00Z",
      "ip_address": "192.168.1.1"
    }
  ],
  "login_attempts": [
    {
      "ip_address": "192.168.1.1",
      "user_agent": "Mozilla/5.0...",
      "success": true,
      "timestamp": "2026-02-09T09:00:00Z"
    }
  ],
  "audit_logs": [
    {
      "action": "POST /api/auth/token/obtain/",
      "timestamp": "2026-02-09T09:00:00Z",
      "ip_address": "192.168.1.1"
    }
  ]
}
```

--- #### 3.2 Anonymize Account

**Endpoint:** `POST /api/privacy/anonymize/`  
**Authentication:** Required  
**Rate Limit:** 1 request per account (irreversible)  
**GDPR Compliance:** Article 17 (Right to be forgotten)

**Request Body:**
```json
{
  "confirmation": "DELETE_MY_ACCOUNT"  // Required for safety
}
```

**Success Response (200 OK):**
```json
{
  "detail": "Account anonymized successfully. You have been logged out.",
  "anonymized_at": "2026-02-09T12:00:00Z"
}
```

**What gets anonymized:**
- first_name → "Redacted"
- last_name → "User"
- email → "redacted_{user_id}_{timestamp}@anonymized.local"
- phone_number → "+250700000000"
- national_id → "" (cleared)
- is_active → False (account disabled)
- Shipment data retained for legal compliance (anonymized references)

--- #### 3.3 View Consent History

**Endpoint:** `GET /api/privacy/consent-history/`  
**Authentication:** Required

**Success Response (200 OK):**
```json
{
  "consents": [
    {
      "id": 1,
      "terms_version": "1.0",
      "accepted_at": "2026-01-01T00:00:00Z",
      "ip_address": "192.168.1.1",
      "user_agent": "Mozilla/5.0..."
    },
    {
      "id": 2,
      "terms_version": "2.0",
      "accepted_at": "2026-02-01T00:00:00Z",
      "ip_address": "192.168.1.5",
      "user_agent": "Mobile App/1.0"
    }
  ]
}
```

--- #### 3.4 Record Consent

**Endpoint:** `POST /api/privacy/consent/`  
**Authentication:** Required

**Request Body:**
```json
{
  "terms_version": "2.0"
}
```

**Success Response (201 Created):**
```json
{
  "id": 3,
  "terms_version": "2.0",
  "accepted_at": "2026-02-09T12:00:00Z",
  "ip_address": "192.168.1.1"
}
```

--- ### 4. RBAC Endpoints

#### 4.1 List Roles

**Endpoint:** `GET /api/rbac/roles/`  
**Authentication:** Required

**Success Response (200 OK):**
```json
{
  "available_roles": [
    {
      "value": "CUSTOMER",
      "label": "Customer",
      "description": "End user who creates and tracks shipments",
      "permissions": [
        "View own shipments",
        "Create new shipments",
        "Track deliveries"
      ],
      "requires_verification": false
    },
    {
      "value": "AGENT",
      "label": "Sector Agent",
      "description": "Manages shipments within assigned sector",
      "permissions": [
        "View sector shipments",
        "Update shipment status",
        "Assign drivers"
      ],
      "requires_verification": true,
      "additional_requirements": ["sector assignment"]
    },
    {
      "value": "DRIVER",
      "label": "Delivery Driver",
      "description": "Delivers packages and updates delivery status",
      "permissions": [
        "View assigned deliveries",
        "Update delivery status",
        "Upload proof of delivery"
      ],
      "requires_verification": true
    },
    {
      "value": "ADMIN",
      "label": "System Administrator",
      "description": "Full system access and user management",
      "permissions": [
        "All permissions",
        "User management",
        "Role assignment",
        "System configuration"
      ],
      "requires_verification": true
    },
    {
      "value": "GOV_OFFICIAL",
      "label": "Government Official",
      "description": "Read-only access for compliance audits",
      "permissions": [
        "View all data (read-only)",
        "Export audit logs",
        "Generate compliance reports"
      ],
      "requires_verification": true,
      "restrictions": ["Cannot modify data"]
    }
  ],
  "current_user": {
    "user_type": "CUSTOMER",
    "assigned_at": "2026-01-01T00:00:00Z",
    "assigned_by": "system"
  }
}
```

--- #### 4.2 Assign Role

**Endpoint:** `POST /api/rbac/assign/`  
**Authentication:** Required (Admin only)  
**Rate Limit:** 100 requests/hour

**Request Body:**
```json
{
  "user_id": 5,
  "role": "AGENT",
  "sector": "Kigali"  // Required for AGENT role
}
```

**Success Response (200 OK):**
```json
{
  "detail": "Role assigned successfully",
  "user_id": 5,
  "old_role": "CUSTOMER",
  "new_role": "AGENT",
  "sector": "Kigali",
  "assigned_by": "admin_user",
  "assigned_at": "2026-02-09T12:00:00Z"
}
```

**Error Responses:**
```json
// 403 Forbidden - Not admin
{
  "detail": "You do not have permission to perform this action."
}

// 400 Bad Request - Invalid role
{
  "role": ["Invalid role. Choose from: CUSTOMER, AGENT, DRIVER, ADMIN, GOV_OFFICIAL"]
}

// 400 Bad Request - Missing sector for agent
{
  "sector": ["Sector is required when assigning AGENT role"]
}
```

--- #### 4.3 View Role History

**Endpoint:** `GET /api/rbac/history/`  
**Authentication:** Required  
**Query Parameters:** `user_id` (optional, admin only)

**Example Request:**
```bash
# View own role history
GET /api/rbac/history/

# Admin views another user's history
GET /api/rbac/history/?user_id=5
```

**Success Response (200 OK):**
```json
{
  "user_id": 5,
  "username": "agent_john",
  "role_history": [
    {
      "role": "CUSTOMER",
      "assigned_by": "system",
      "assigned_at": "2026-01-01T00:00:00Z"
    },
    {
      "role": "AGENT",
      "assigned_by": "admin_user",
      "assigned_at": "2026-02-09T12:00:00Z",
      "metadata": {
        "sector": "Kigali"
      }
    }
  ]
}
```

--- ### 5. Audit Endpoints

#### 5.1 View Audit Logs

**Endpoint:** `GET /api/audit/logs/`  
**Authentication:** Required (Admin or Gov Official)  
**Query Parameters:**
- `user_id` (integer): Filter by user
- `action` (string): Filter by action type
- `start_date` (ISO 8601): Filter from date
- `end_date` (ISO 8601): Filter to date
- `limit` (integer): Results per page (default: 100, max: 1000)

**Example Request:**
```bash
GET /api/audit/logs/?user_id=1&start_date=2026-02-01&limit=50
```

**Success Response (200 OK):**
```json
{
  "count": 150,
  "next": "http://127.0.0.1:8000/api/audit/logs/?user_id=1&limit=50&offset=50",
  "previous": null,
  "results": [
    {
      "id": 1,
      "user": {
        "id": 1,
        "username": "john_doe"
      },
      "action": "POST /api/auth/token/obtain/",
      "ip_address": "192.168.1.1",
      "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)...",
      "method": "POST",
      "path": "/api/auth/token/obtain/",
      "status_code": 200,
      "timestamp": "2026-02-09T09:00:00Z",
      "metadata": {
        "login_success": true
      }
    },
    {
      "id": 2,
      "user": {
        "id": 1,
        "username": "john_doe"
      },
      "action": "GET /api/privacy/my-data/",
      "ip_address": "192.168.1.1",
      "user_agent": "PostmanRuntime/7.32.1",
      "method": "GET",
      "path": "/api/privacy/my-data/",
      "status_code": 200,
      "timestamp": "2026-02-09T10:30:00Z"
    }
  ]
}
```

--- ## Error Codes

### HTTP Status Codes

| Code | Meaning | Example |
|------|---------|---------|
| 200 | OK | Successful GET/POST/PUT |
| 201 | Created | User registered successfully |
| 400 | Bad Request | Invalid JSON or validation error |
| 401 | Unauthorized | Invalid credentials or expired token |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource doesn't exist |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server-side error |
| 501 | Not Implemented | Feature coming soon (e.g., biometric) |

### Custom Error Codes

```json
{
  "error_code": "ACCOUNT_LOCKED",
  "detail": "Account temporarily locked due to failed login attempts",
  "retry_after": 300  // seconds
}
```

| Error Code | Description | Resolution |
|------------|-------------|------------|
| `ACCOUNT_LOCKED` | Too many failed login attempts | Wait 5 minutes |
| `OTP_EXPIRED` | OTP code expired | Request new OTP |
| `OTP_LIMIT_EXCEEDED` | Too many OTP requests | Wait 1 hour |
| `INVALID_NID` | National ID format invalid | Check 16-digit format |
| `KYC_REQUIRED` | Action requires higher KYC level | Complete verification |
| `TOKEN_BLACKLISTED` | JWT token has been invalidated | Re-login |

--- ## Rate Limiting

### Production Limits (DEBUG=False)

| Endpoint Category | Anonymous | Authenticated |
|-------------------|-----------|---------------|
| General API | 100/hour | 1,000/hour |
| Login | 5/5 minutes | N/A |
| Registration | 10/hour | N/A |
| OTP Requests | 3/hour | 3/hour |
| Password Reset | 3/hour | 3/hour |
| Data Export | N/A | 5/day |

### Development Mode (DEBUG=True)

All rate limiting **disabled** for easier testing.

### Rate Limit Headers

```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 987
X-RateLimit-Reset: 1644400800  // Unix timestamp
```

--- ## Webhooks

### Coming Soon

IshemaLink will support webhooks for real-time notifications:

**Planned Events:**
- `user.verified` - User completes KYC verification
- `user.login.suspicious` - Login from new IP detected
- `otp.failed` - Failed OTP attempts threshold reached
- `role.changed` - User role modified by admin

**Webhook Payload Example:**
```json
{
  "event": "user.verified",
  "timestamp": "2026-02-09T12:00:00Z",
  "data": {
    "user_id": 1,
    "kyc_level": 2,
    "verified_at": "2026-02-09T12:00:00Z"
  }
}
```

--- ## Interactive Documentation

**Swagger UI:** http://127.0.0.1:8000/api/docs/  
Try all endpoints directly in your browser!

**ReDoc:** http://127.0.0.1:8000/api/redoc/  
Cleaner, mobile-friendly API reference.

--- **Questions?** Email: seyi.adebayo@alustudent.com  
**GitHub:** https://github.com/ALU-BSE/adpy-26j-Seyiranky
