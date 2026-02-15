IshemaLink has successfully processed its first 5,000 shipments, connecting farmers in Musanze to buyers in Kigali. However, the Rwanda Utilities Regulatory Authority (RURA) and the National Cyber Security Authority (NCSA) have flagged the platform for a compliance audit.

With the upcoming expansion into cross-border trade (EAC), the system must now handle sensitive tax documents and high-value cargo data. As the Lead Security Engineer, you are tasked with hardening the application to meet Rwanda's Data Protection and Privacy Law while ensuring that rural agents with poor connectivity can still access the system securely.

Business Context:

Regulatory Compliance: Strict adherence to Rwanda's Data Protection Law (Law N° 058/2021).

Device Diversity: Agents use shared tablets in Sector offices; Truck drivers use personal smartphones.

High-Value Risk: Fraud prevention is critical—only verified agents should release cargo.

Auditability: Every view of a cargo manifest must be logged for customs inspection.

Assignment Tasks
Task 1: Hybrid Authentication Strategy
Scenario: IshemaLink requires a flexible authentication strategy. Sector Agents working on shared tablets need Session-based auth (auto-logout on close), while Truck Drivers moving through network "dead zones" need JWT (JSON Web Tokens) for persistent mobile access.

Requirements:

Session Auth: For web dashboard users (Admins, Sector Agents).

JWT Auth: For mobile app users (Drivers, Customers).

Basic Auth: Strictly restricted to development/testing environments.

Rate Limiting: Prevent brute-force attacks on login endpoints.

Deliverables:

Hybrid authentication middleware.

Customized JWT claim configuration (including user_type in the token).

Rate limiting implementation (e.g., max 5 login attempts per minute).

OpenAPI security schemes definition.

Required API Endpoints:

POST /api/auth/login/session/ - Web dashboard login

POST /api/auth/logout/ - Universal logout

POST /api/auth/token/obtain/ - Get JWT pair (Access/Refresh)

POST /api/auth/token/refresh/ - Refresh expired access token

GET /api/auth/whoami/ - Return current user details & auth method

POST /api/auth/password/change/ - Authenticated password change

Key Features to Implement:

Dual-strategy middleware (checks Session first, then JWT header).

Token blacklist/whitelist for logout capability in JWT.

Security headers (HSTS, X-Content-Type-Options).

Throttle/Rate-limit classes applied to Auth views.

OpenAPI Documentation Requirements:

Define BearerAuth (JWT) and CookieAuth (Session) schemes.

Document error responses for 401 Unauthorized vs 403 Forbidden.

Explain rate-limit headers (X-RateLimit-Limit, X-RateLimit-Remaining).

Assessment Criteria:

Successful login flows for both Session and JWT.

Rate limiting effectively blocks excessive attempts.

Correct distinction between Authentication (who you are) and Authorization (what you can do).

Task 2: Centralized Identity Service (CIS)
Scenario: To prevent cargo theft, IshemaLink must verify the identity of every human in the chain. You will build a centralized service that validates user identities against Rwandan contexts before they are allowed to handle shipments.

Requirements:

NID Verification: Link users to a valid Rwanda National ID.

Phone Verification: OTP simulation for +250 numbers.

Account Recovery: Secure reset flow for users who lost their phone.

Profile Completeness: Users cannot ship items until "Verified".

Deliverables:

User Profile extension with Verification Status flags.

Mock SMS Service for OTP generation.

Registration workflow with multi-step verification.

Documentation on the Identity Verification lifecycle.

Required API Endpoints:

POST /api/identity/register/ - Initial account creation

POST /api/identity/verify-otp/ - Validate SMS code

POST /api/identity/kyc/nid/ - Submit NID for verification

POST /api/identity/recover/initiate/ - Start recovery (send OTP)

POST /api/identity/recover/confirm/ - Reset credentials

GET /api/identity/status/ - Check current verification level

Key Features to Implement:

KYC Logic: is_verified boolean that defaults to False.

NID Algorithm: Validate 16 digits + birth year consistency check.

OTP Simulation: Generate a 6-digit code, store in Cache/Redis with 5-minute expiry.

Step-Up Auth: Require OTP validation before critical actions (e.g., changing password).

OpenAPI Documentation Requirements:

Detailed schemas for Registration and Verification payloads.

Status codes for "Account Created" vs "Account Verified".

Documentation of the OTP expiry and retry logic.

Assessment Criteria:

Registration flow allows creation but restricts access until verified.

OTP logic prevents reuse of codes.

NID validation logic catches common format errors.

Task 3: Data Privacy & The "Glass Log"
Scenario: Under Rwanda’s Data Protection Law, IshemaLink is a "Data Controller." You store sensitive data: Customer NIDs, Cargo Values, and Tax IDs. You must implement Field-Level Encryption for this data and a "Glass Log" (Audit Trail) that records every time a human views this sensitive data.

Requirements:

Encryption: tax_id and nid_number must be encrypted in the database (At Rest).

Audit Logging: Middleware that logs Who, When, and Which Data was accessed.

Data Export: JSON export of all data IshemaLink holds on a specific user.

Right to be Forgotten: Soft-delete mechanism to anonymize user data.

Deliverables:

Encrypted Model Fields implementation.

Audit Log Model and Middleware.

Privacy Dashboard API.

Compliance Report generation endpoint.

Required API Endpoints:

GET /api/privacy/my-data/ - Download personal data (JSON)

POST /api/privacy/anonymize/ - Request account deletion (GDPR style)

GET /api/compliance/audit-logs/ - (Admin Only) View access history

GET /api/privacy/consent-history/ - View agreed terms & versions

Key Features to Implement:

Fernet Encryption: Use cryptography library to encrypt specific model fields.

Audit Middleware: Intercept GET requests to sensitive views and write to AuditLog.

Anonymization: Replace names/phones with "Redacted" upon deletion request.

Consent Tracking: Store version of Terms of Service agreed to by user.

OpenAPI Documentation Requirements:

Mark sensitive fields in schemas description.

Document the "Right to Erasure" process.

Define the structure of the Data Export JSON.

Assessment Criteria:

Database inspection shows encrypted text (ciphertext), not plain text NIDs.

Accessing a Shipment Detail page creates an entry in the Audit Log.

Data Export endpoint returns comprehensive user history.

Task 4: Role-Based Access Control (The Logistics Hierarchy)
Scenario: A Truck Driver should not see the financial details of a shipment, only the destination. A Sector Agent should not see shipments belonging to a different district. A RURA Inspector needs read-only access to everything.

Requirements:

Granular Permissions: Restrict API access based on User Role AND Data Ownership.

Object-Level Permissions: "Can view this specific shipment."

GovTech Integration: Special role for RURA/RRA officials.

Deliverables:

Custom Permission Classes (DRF).

Role Management System.

RURA/Customs Portal API endpoints.

Matrix of Roles vs. Endpoints.

Required API Endpoints:

GET /api/rbac/roles/ - List available roles

POST /api/rbac/assign/ - Promote user (e.g., Customer -> Driver)

GET /api/gov/manifests/ - (Gov Role) Read-only view of all cargo

GET /api/ops/sector-stats/ - (Agent Role) Stats for their specific sector only

Key Features to Implement:

Custom Permission: IsSectorAgent, IsOwnerOrReadOnly, IsGovOfficial.

QuerySet Filtering: get_queryset() methods that return different results based on request.user.

Field-Level Security: Serializers that hide price field if user is a Driver.

OpenAPI Documentation Requirements:

Document which Roles are required for each endpoint.

Explain the "Government View" data structure.

Define error responses for Permission Denied (403).

Assessment Criteria:

Agents cannot access data outside their assigned Sector.

Drivers cannot see pricing data.

Government role has global read access but zero write access.

Learning Resources
Authentication & Compliance:

Rwanda Data Protection Law (Official Gazette)Links to an external site.

Django Rest Framework: Authentication GuideLinks to an external site.

Simple JWT DocumentationLinks to an external site.

Security Implementation:

The Twelve Factor AppLinks to an external site.
Storing Secrets Safely (Environment Variables)Links to an external site.

Mozilla Web Security GuidelinesLinks to an external site.

Field Level Encryption in Django (django-fernet-fields)Links to an external site.

AlternativeLinks to an external site.
RBAC & Permissions:

DRF Permissions & Object Level PermissionsLinks to an external site.

Role-Based Access Control Design PatternsLinks to an external site.

Django SpecificLinks to an external site.
Anti-Plagiarism Measures
Prohibited AI Usage (NOT ALLOWED):

Asking AI to "Write the full authentication views.py file".

Generating the complete Audit Log middleware code block.

Copy-pasting entire NID validation algorithms without understanding.

Allowed AI Usage (ALLOWED):

"Explain the difference between Session and JWT auth."

"Generate a Regex pattern for Rwanda phone numbers."

"Check my OpenAPI schema for syntax errors."

"Suggest fields needed for a compliant Audit Log model."

Submission Requirements
Same GitHub Repository from Formative 1: * Branch: feature/security-hardening.

README.md: Include a section on "Security Decisions" explaining why you chose your rate limits and token expiry times.

Technical Documentation:

Threat Model: A 1-page document listing 3 potential risks to IshemaLink (e.g., "Insider Threat - Rogue Agent") and how your code mitigates them.

API Specs: Interactive Swagger/Redoc accessible at /api/docs/.

Video Demo (10 min):

Demonstrate a failed login (Rate Limit).

Show the Audit Log increasing count as you view data.

Show the database state (Encrypted fields) vs API response (Decrypted).

Support & Submission
For Support: Use the provided Office Hours link for any clarifications or technical assistance.

Submission: All submissions must be done via GitHub Classroom. No individual GitHub URLs will be accepted.

For any support or clarifications, please use this Office Hour linkLinks to an external site.

Rubric
Safe boda - Formative 2
Safe boda - Formative 2
Criteria	Ratings	Pts
This criterion is linked to a Learning OutcomeAuthentication Strategy
15 to >12.0 pts
Excellent
Seamless implementation of both Session (Web) and JWT (Mobile) auth. Token blacklist/whitelist logic works correctly for logout. Custom user model correctly utilizes the hybrid middleware.
12 to >9.0 pts
Good
Both methods implemented but with minor integration issues. Logout might not fully invalidate JWTs immediately.
9 to >4.5 pts
Satisfactory
Basic JWT implementation present, but Session auth is missing or conflicts. Logout logic is weak.
4.5 to >0 pts
Needs Improvement
Only Basic Auth used or Authentication is non-functional/insecure.
15 pts
This criterion is linked to a Learning OutcomeIdentity Verification & KYC
15 to >12.0 pts
Excellent
Complete KYC flow: NID validation logic (16-digits + birth year check), OTP simulation with expiry, and profile verification locking. Users cannot ship until verified.
12 to >9.0 pts
Good
Verification logic works but allows some edge cases (e.g., NID length check only). OTP simulation exists but lacks proper expiry or retry limits.
9 to >4.5 pts
Satisfactory
Basic flags (is_verified) present but can be easily bypassed. Validation is minimal.
4.5 to >0 pts
Needs Improvement
No identity verification logic implemented.
15 pts
This criterion is linked to a Learning OutcomeData Privacy & Encryption
15 to >12.0 pts
Excellent
Field-level encryption (Fernet) successfully applied to sensitive fields (nid, tax_id) in the DB. Data export returns clean JSON. Anonymization (Right to Erasure) works correctly.
12 to >9.0 pts
Good
Encryption implemented but keys are hardcoded (security risk) or data export is messy. Anonymization logic exists but leaves some traces.
9 to >4.5 pts
Satisfactory
Basic encryption attempts but data is still readable in admin/DB. Data export missing.
4.5 to >0 pts
Needs Improvement
Sensitive data stored in plain text. No compliance features.
15 pts
This criterion is linked to a Learning OutcomeRole-Based Access Control (RBAC)
15 to >12.0 pts
Excellent
Granular permissions (IsSectorAgent, IsGovOfficial) strictly enforce data visibility. Object-level permissions prevent users from seeing other sectors' data.
12 to >9.0 pts
Good
Roles exist and restrict access to endpoints, but object-level filtering (get_queryset) is weak or inconsistent.
9 to >4.5 pts
Satisfactory
Basic Admin vs User distinction only. No specific Sector or Gov roles implementation.
4.5 to >0 pts
Needs Improvement
No RBAC; all authenticated users can see all data.
15 pts
This criterion is linked to a Learning OutcomeAudit Logging & "Glass Log"
10 to >8.0 pts
Excellent
Middleware captures every read access to sensitive data (Who, When, What). Admin API provides a clear, searchable history of these logs.
8 to >6.0 pts
Good
Logging works for write actions but misses read access. Logs are stored but hard to query.
6 to >3.0 pts
Satisfactory
Basic manual logging in views (no middleware). Inconsistent coverage.
3 to >0 pts
Needs Improvement
No audit trail mechanism implemented.
10 pts
This criterion is linked to a Learning OutcomeSecurity Middleware & Rate Limiting
10 to >8.0 pts
Excellent
Rate limiting effectively blocks brute force on login endpoints. Security headers (HSTS, etc.) present. Environment variables used for all secrets.
8 to >6.0 pts
Good
Rate limiting present but threshold is too high or low. Some secrets exposed in settings.
6 to >3.0 pts
Satisfactory
Basic throttling enabled globally without specific login protection.
3 to >0 pts
Needs Improvement
No rate limiting or security headers. Secrets hardcoded in Git.
10 pts
This criterion is linked to a Learning OutcomeAPI Documentation (Security Specs)
10 to >8.0 pts
Excellent
OpenAPI specs clearly define Security Schemes (Bearer/Cookie). Error responses (401 vs 403) are well documented. Sensitive fields marked in schemas.
8 to >6.0 pts
Good
Docs generated but security schemes are vague. Good schemas otherwise.
6 to >3.0 pts
Satisfactory
Basic auto-docs. Security requirements not clearly indicated.
3 to >0 pts
Needs Improvement
Missing or broken documentation.
10 pts
This criterion is linked to a Learning OutcomeType Annotations & Code Quality
10 to >8.0 pts
Excellent
Comprehensive, accurate annotations especially in Security/Auth modules. Clean code structure following PEP 8.
8 to >6.0 pts
Good
Most functions annotated. Minor styling issues.
6 to >3.0 pts
Satisfactory
Basic annotations present in key functions.
3 to >0 pts
Needs Improvement
Minimal or incorrect annotations.
10 pts
Total Points: 100
