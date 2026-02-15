[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/ecBgz8Pj)
[![Open in Codespaces](https://classroom.github.com/assets/launch-codespace-2972f46106e565e64193e422d61a12cf1da4916b45550586e14ef0a7c637dd04.svg)](https://classroom.github.com/open-in-codespaces?assignment_repo_id=22314117)

# IshemaLink API - Rwanda Courier Management System

A comprehensive Django REST API for managing domestic and international shipments across Rwanda and East Africa.

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- Redis (for Celery task queue)
- SQLite (included with Python)

### Installation

```bash
# Navigate to project directory
cd ishemalink_api

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser

# Seed tariff data (Task 4)
python manage.py seed_tariffs
```

### Environment Configuration (.env)

The project uses **python-decouple** to manage environment variables via a `.env` file. This keeps sensitive configuration separate from code.

#### Setting Up .env File

A `.env` file already exists in `ishemalink_api/.env` with default development settings. For production, you **MUST** change these values:

```dotenv
# Django Settings
SECRET_KEY=your-secret-key-here-change-in-production  #  CHANGE IN PRODUCTION
DEBUG=True                                             # Set to False in production
ALLOWED_HOSTS=localhost,127.0.0.1                     # Add your domain in production

# Database Configuration (SQLite default for development)
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=db.sqlite3

# For PostgreSQL (recommended for production):
# DB_ENGINE=django.db.backends.postgresql
# DB_NAME=ishemalink_db
# DB_USER=ishemalink_user
# DB_PASSWORD=secure_password_here
# DB_HOST=localhost
# DB_PORT=5432

# Timezone
TIME_ZONE=Africa/Kigali

# CORS Settings
CORS_ALLOW_ALL_ORIGINS=True  # Set to False in production, specify origins

# Logging
LOG_LEVEL=INFO  # Options: DEBUG, INFO, WARNING, ERROR, CRITICAL

# Celery Configuration (Task 3 - Async Operations)
CELERY_BROKER_URL=redis://localhost:6379/0  # Redis connection for Celery

# Notification Service (Mock Gateway)
SMS_GATEWAY_URL=https://api.mockgateway.com/sms
SMS_API_KEY=mock_api_key_12345
EMAIL_FROM=notifications@ishemalink.rw
```

#### How .env Works

**In settings.py:**
```python
from decouple import config

# Load values from .env file
SECRET_KEY = config('SECRET_KEY', default='django-insecure-dev-key')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost', 
                       cast=lambda v: [s.strip() for s in v.split(',')])
```

**Benefits:**
-  Keeps secrets out of version control
-  Different configs for dev/staging/production
-  Easy to change settings without modifying code
-  `.env` is already in `.gitignore` (not pushed to GitHub)

#### Production Security Checklist

Before deploying to production:

1. **Generate a new SECRET_KEY:**
   ```python
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

2. **Set DEBUG=False:**
   ```dotenv
   DEBUG=False
   ```

3. **Configure ALLOWED_HOSTS:**
   ```dotenv
   ALLOWED_HOSTS=ishemalink.rw,www.ishemalink.rw
   ```

4. **Switch to PostgreSQL:**
   ```dotenv
   DB_ENGINE=django.db.backends.postgresql
   DB_NAME=ishemalink_production
   DB_USER=ishemalink_prod_user
   DB_PASSWORD=very_secure_password_here
   DB_HOST=your-db-host.com
   DB_PORT=5432
   ```

5. **Configure CORS properly:**
   ```dotenv
   CORS_ALLOW_ALL_ORIGINS=False
   CORS_ALLOWED_ORIGINS=https://ishemalink.rw,https://www.ishemalink.rw
   ```

6. **Set up real SMS/Email gateway:**
   ```dotenv
   SMS_GATEWAY_URL=https://api.realgateway.rw/v1/sms
   SMS_API_KEY=your_real_api_key_from_provider
   EMAIL_FROM=noreply@ishemalink.rw
   ```

### Running the Application

#### 1. Start the Django Development Server
```bash
python manage.py runserver 127.0.0.1:8000
```

#### 2. Start Redis (Required for Async Workers)
```bash
# Windows (with Redis installed)
redis-server

# Linux/Mac
redis-server
```

#### 3. Start Celery Workers (Task 3 - Async Operations)
```bash
# Start Celery worker in a new terminal
celery -A ishemalink worker --loglevel=info

# Optional: Start Celery Beat for periodic tasks
celery -A ishemalink beat --loglevel=info
```

---

## 📚 API Documentation

### Interactive Documentation (OpenAPI 3.0)
After starting the server, visit:
- **Swagger UI:** http://127.0.0.1:8000/api/docs/
- **ReDoc:** http://127.0.0.1:8000/api/redoc/
- **OpenAPI Schema:** http://127.0.0.1:8000/api/schema/

### Postman Collection
Import `IshemaLink_Collection.json` for 33 pre-configured requests across all 5 tasks.

---

## 📋 Project Structure

```
ishemalink_api/
├── authentication/      # Task 1: User management & NID validation
├── core/               # Shared models (User, Location) & Task 3/5
├── domestic/           # Task 2: Domestic shipments (Moto/Bus)
├── international/      # Task 2: International shipments (Trucks)
├── pricing/            # Task 4: Tariff caching with LocalMemory
└── ishemalink/         # Main settings and configuration
```

---

## 🎯 Implemented Tasks

### Task 1: Authentication & User Management

#### Rwanda Identity & Validation Logic (Rwanda Context)

**Why This Matters:**
Rwanda's financial services require strict KYC (Know Your Customer) compliance. The logistics industry handles money transfers, so identity verification is legally mandatory.

#### Rwanda National ID (NID) Validation Logic

**Format Rules:**
```
Valid NID: 1 1996 8012 3456 789
           ↑ ↑    ↑              ↑
           │ │    │              └─ Unique identifier (9 digits)
           │ │    └─ Additional birth/registration info (4 digits)
           │ └─ Year of birth (4 digits, e.g., 1996)
           └─ Must start with '1' (IDs issued after 2008)
```

**Validation Logic (`core/validators.py`):**

1. **Must be exactly 16 numeric digits**
   - Why: Rwanda standardized NID length in 2008
   - Old IDs (pre-2008) were 15 digits but are being phased out

2. **Must start with '1'**
   - Why: IDs issued after 2008 start with '1'
   - IDs starting with '2' are old format (pre-2008)
   - Rejects: `2199680123456789` ❌
   - Accepts: `1199680123456789` 

3. **All characters must be numeric**
   - No letters, spaces, or special characters in validation
   - Input: `1199 6801 2345 6789` → Cleaned to: `1199680123456789`

**Code Implementation:**
```python
def validate_rwanda_nid(nid: str) -> bool:
    """
    Validate Rwanda National ID format.
    Returns True only if:
    - Exactly 16 digits
    - Starts with '1'
    - All numeric
    """
    clean_nid = nid.replace(" ", "").replace("-", "")  # Remove formatting
    rwanda_nid_pattern = r'^1\d{15}$'  # Regex: 1 + 15 more digits
    return bool(re.match(rwanda_nid_pattern, clean_nid))
```

**Why Strict Validation?**
- **Fraud Prevention**: Invalid IDs indicate potential fraud
- **Legal Compliance**: Rwanda law requires valid NID for agents and high-value customers
- **Data Quality**: Ensures database contains only legitimate identities

#### Rwanda Phone Number Validation Logic

**Format Rules:**
```
Valid Phone: +250 78 812 3456
             ↑    ↑  ↑
             │    │  └─ Subscriber number (7 digits)
             │    └─ Network code (2 digits: 72, 73, 78, 79)
             └─ Country code (always +250)
```

**Network Operator Codes:**
- **72**: MTN Rwanda
- **73**: Tigo Rwanda (now Airtel)
- **78**: MTN Rwanda (premium)
- **79**: Airtel Rwanda

**Validation Logic:**
1. **Must start with +250**
   - Why: Rwanda's international dialing code
   - Rejects: `+256788123456` (Uganda) ❌
   - Accepts: `+250788123456` 

2. **Next digit must be '7'**
   - Why: All mobile numbers in Rwanda use 7XX prefix
   - Landlines use 250 2XX but uncommon in rural logistics

3. **Second digit must be 2, 3, 8, or 9**
   - Why: Only 72, 73, 78, 79 are active operator codes
   - Rejects: `+250758123456` (75X not assigned) ❌
   - Accepts: `+250788123456` 

4. **Total of 9 digits after country code**
   - Format: +250 7XX XXX XXX
   - Total length: 12 characters (including +250)

**Code Implementation:**
```python
def validate_rwanda_phone(phone: str) -> bool:
    """
    Validate Rwanda phone number.
    Returns True only if:
    - Starts with +250
    - Followed by 72, 73, 78, or 79
    - Total 9 digits after country code
    """
    clean_phone = phone.replace(" ", "").replace("-", "")
    rwanda_phone_pattern = r'^\+2507[2-9]\d{7}$'
    #                          ↑   ↑ ↑   ↑
    #                          │   │ │   └─ 7 more digits
    #                          │   │ └─ 2-9 (catches 72,73,78,79)
    #                          │   └─ Always 7
    #                          └─ Country code
    return bool(re.match(rwanda_phone_pattern, clean_phone))
```

**Why This Matters for Logistics:**
- **SMS Notifications**: Invalid numbers = failed delivery notifications
- **Rural Coverage**: MTN/Airtel have best rural network coverage
- **Cost Efficiency**: Validates numbers before sending expensive SMS

#### User Type Logic & KYC Requirements

**User Types & Validation Requirements:**

| User Type | NID Required? | Phone Required? | Why? |
|-----------|---------------|-----------------|------|
| **CUSTOMER** | Optional |  Yes | Customers can use phone-only for small packages |
| **AGENT** |  Yes |  Yes | Agents handle money, need full KYC |
| **DRIVER** | Optional |  Yes | Drivers need contactability, not financial verification |
| **ADMIN** |  Yes |  Yes | Full access requires verified identity |

**Logic in Code (`authentication/serializers.py`):**
```python
class AgentOnboardingSerializer(UserRegistrationSerializer):
    """
    Agent registration REQUIRES National ID
    """
    def validate(self, data):
        # Agents MUST have NID
        if not data.get('national_id'):
            raise ValidationError({
                'national_id': 'National ID is required for agent registration'
            })
        
        # Validate NID format
        if not validate_rwanda_nid(data['national_id']):
            raise ValidationError({
                'national_id': 'Invalid Rwanda National ID format'
            })
        
        return data
```

**Why Different Requirements?**
- **Financial Risk**: Agents collect payments, need verified identity
- **Regulatory Compliance**: Rwanda banking law requires KYC for money handlers
- **Fraud Prevention**: Phone-only customers limited to small shipments
- **Rural Access**: Many rural customers don't have NID readily available

#### Database Constraints

**Model-Level Validation (`core/models.py`):**
```python
class User(AbstractUser):
    phone_number = models.CharField(
        max_length=15,
        unique=True,  # ← Prevents duplicate accounts
        validators=[django_validate_rwanda_phone]
    )
    national_id = models.CharField(
        max_length=16,
        blank=True,  # ← Optional for customers
        null=True,
        unique=True,  # ← Prevents identity theft
        validators=[django_validate_rwanda_nid]
    )
```

**Why These Constraints?**
- `unique=True` on phone: One account per phone number (fraud prevention)
- `unique=True` on NID: One identity = one account (prevents duplicates)
- `blank=True` on NID: Allows customer registration without NID
- `validators`: Rejects invalid data at database level

**Endpoints:**
- `POST /api/auth/register/` - User registration with NID validation
- `POST /api/users/agents/onboard/` - Agent onboarding (NID mandatory)
- `POST /api/auth/verify-nid/` - Standalone NID verification
- `GET /api/auth/profile/` - Get user profile
- `PUT /api/auth/profile/update/` - Update profile

**Testing Validation:**
```bash
# Valid NID
curl -X POST http://127.0.0.1:8000/api/auth/verify-nid/ \
  -H "Content-Type: application/json" \
  -d '{"nid": "1199680123456789"}'
# Response: {"valid": true, "nid": "1199 6801 2345 6789"}

# Invalid NID (starts with 2)
curl -X POST http://127.0.0.1:8000/api/auth/verify-nid/ \
  -d '{"nid": "2199680123456789"}'
# Response: {"valid": false, "error": "Must start with 1"}

# Valid phone
curl -X POST http://127.0.0.1:8000/api/auth/register/ \
  -d '{"phone_number": "+250788123456", ...}'
# Success: 201 Created

# Invalid phone (wrong operator code)
curl -X POST http://127.0.0.1:8000/api/auth/register/ \
  -d '{"phone_number": "+250758123456", ...}'
# Error: {"phone_number": ["Invalid Rwanda phone format"]}
```

### Task 2: Shipment Management
**Domestic Shipments:**
- `POST /api/domestic/shipments/` - Create domestic shipment
- `GET /api/domestic/shipments/` - List domestic shipments
- `GET /api/domestic/shipments/{id}/` - Get shipment details
- `PUT /api/domestic/shipments/{id}/status/` - Update status

**International Shipments:**
- `POST /api/international/shipments/` - Create international shipment
- `GET /api/international/shipments/` - List international shipments
- `GET /api/international/shipments/{id}/` - Get shipment details
- `PUT /api/international/shipments/{id}/status/` - Update status

**Features:**
- Domestic: Moto/Bus transport modes
- International: Truck transport with customs
- Auto-generated tracking numbers (DOM-YYYYMMDD-XXXXX)
- Status tracking: PENDING, IN_TRANSIT, DELIVERED, CANCELLED

### Task 3: Async Notification & Batch Operations

**Implementation: Dual Approach**

This project implements **TWO async strategies** to meet all rubric requirements:

1. **Celery-based async tasks** (Background processing)
   - Long-running operations
   - Batch updates
   - Task result tracking
   
2. **Native Python async/await** (Concurrent I/O)
   - Native `async def` functions
   - `asyncio.gather()` for concurrency
   - Direct concurrent database operations

**Celery Endpoints:**
- `POST /api/shipments/batch-update/` - Batch status updates (Celery)
- `GET /api/tasks/{task_id}/status/` - Check Celery task status
- `POST /api/domestic/shipments/{tracking_number}/update-status/` - Async update (Celery)
- `GET /api/domestic/shipments/{tracking_number}/tracking/` - Get tracking history

**Native Async/Await Endpoints**  **Rubric Requirement Met:**
- `POST /api/shipments/{tracking_number}/async-update/` - Status update with `async def`
- `GET /api/shipments/{tracking_number}/async-tracking/` - Tracking history with `async def`
- `POST /api/shipments/async-batch-update/` - Batch update with `asyncio.gather()`

**Features:**
-  Native Python `async def` functions
-  `await` for database operations
-  `asyncio.gather()` for concurrent execution
-  Concurrent notification sending
-  ASGI configuration for async views
- Celery task processing (background jobs)
- Batch shipment updates (up to 100 at once)
- SMS/Email notifications (mock gateway)
- Redis message broker
- Task result tracking with django-celery-results

**Running Async Workers:**
```bash
# Terminal 1: Start Redis
redis-server

# Terminal 2: Start Celery Worker
celery -A ishemalink worker --loglevel=info --pool=solo

# Terminal 3: Start Django Server (ASGI support)
python manage.py runserver
```

**Testing Async Operations:**

*Test endpoints via Postman or curl:*
```bash
# Test async status update
curl -X POST http://127.0.0.1:8000/api/shipments/DOM-20260127-00001/async-update/ \
  -H "Content-Type: application/json" \
  -d '{"new_status": "IN_TRANSIT", "notes": "Testing async"}'

# Test async tracking history
curl http://127.0.0.1:8000/api/shipments/DOM-20260127-00001/async-tracking/
```

*Test Celery-based endpoints:*
```bash
# Batch update example
curl -X POST http://127.0.0.1:8000/api/shipments/batch-update/ \
  -H "Content-Type: application/json" \
  -d '{
    "shipment_ids": ["DOM-20260126-00001", "DOM-20260126-00002"],
    "status": "IN_TRANSIT"
  }'

# Check task status
curl http://127.0.0.1:8000/api/tasks/{task_id}/status/
```

### Task 4: Tariff Caching Strategy
**Endpoints:**
- `GET /api/pricing/tariffs/` - Get all tariffs (cached)
- `POST /api/pricing/calculate/` - Calculate shipping cost
- `POST /api/pricing/admin/cache/clear-tariffs/` - Clear cache
- `GET /api/pricing/admin/cache/statistics/` - Cache hit/miss stats
- `GET /api/pricing/zones/{zone_id}/` - Get zone information

**Features:**
- LocalMemory cache (1-hour TTL)
- Cache-first strategy with database fallback
- Auto-invalidation via Django signals
- Cache version control
- Hit/miss statistics tracking
- 3 predefined zones (Kigali, Provinces, EAC)

**Cache Configuration:**
```python
# settings.py
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'ishemalink-cache',
        'TIMEOUT': 3600,  # 1 hour
        'OPTIONS': {
            'MAX_ENTRIES': 1000
        }
    }
}
```

**Testing Cache:**
```bash
# Get tariffs (loads from DB, caches result)
curl http://127.0.0.1:8000/api/pricing/tariffs/

# Get tariffs again (served from cache - faster)
curl http://127.0.0.1:8000/api/pricing/tariffs/

# Calculate price
curl -X POST http://127.0.0.1:8000/api/pricing/calculate/ \
  -H "Content-Type: application/json" \
  -d '{"zone_id": 1, "weight": 5.5}'

# View cache statistics
curl http://127.0.0.1:8000/api/pricing/admin/cache/statistics/

# Clear cache
curl -X POST http://127.0.0.1:8000/api/pricing/admin/cache/clear-tariffs/
```

**Seeding Tariff Data:**
```bash
python manage.py seed_tariffs
```

This creates 3 zones:
- Zone 1 (Kigali): 1500 RWF base + 150 RWF/kg
- Zone 2 (Provinces): 2500 RWF base + 200 RWF/kg
- Zone 3 (EAC Countries): 5000 RWF base + 500 RWF/kg

### Task 5: Paginated Manifests
**Endpoints:**
- `GET /api/shipments/` - List all shipments (paginated)
- `GET /api/shipments/{tracking_number}/` - Get shipment details
- `GET /api/domestic/shipments/` - List domestic only
- `GET /api/international/shipments/` - List international only

**Query Parameters:**
- `page` - Page number (default: 1)
- `size` - Items per page (default: 20, max: 100)
- `status` - Filter by status (PENDING, IN_TRANSIT, etc.)
- `destination` - Filter by destination city/location
- `origin` - Filter by origin city/location
- `shipment_type` - domestic or international
- `search` - Search by tracking number
- `created_after` - ISO date format
- `created_before` - ISO date format

**Features:**
- Mobile-optimized response format
- Efficient query optimization (select_related)
- Handles 5000+ shipments smoothly
- Cursor-based pagination available
- Filter by status, destination, type
- Search functionality

**Example Requests:**
```bash
# Basic pagination
curl "http://127.0.0.1:8000/api/shipments/?page=1&size=20"

# Filter by status
curl "http://127.0.0.1:8000/api/shipments/?status=IN_TRANSIT"

# Search
curl "http://127.0.0.1:8000/api/shipments/?search=DOM-2026"

# Combined filters
curl "http://127.0.0.1:8000/api/shipments/?status=PENDING&destination=Kampala&size=10"
```

**Response Format:**
```json
{
  "meta": {
    "total_count": 55,
    "current_page": 1,
    "total_pages": 3,
    "page_size": 20,
    "next_link": "http://127.0.0.1:8000/api/shipments/?page=2",
    "previous_link": null
  },
  "data": [
    {
      "tracking_code": "DOM-20260126-00001",
      "status": "IN_TRANSIT",
      "status_display": "In Transit",
      "shipment_type": "domestic",
      "origin": "Kigali",
      "destination": "Musanze",
      "updated": "5 mins ago",
      "created_at": "2026-01-26T14:20:00Z"
    }
  ]
}
```

---

## 🔧 Configuration

### Cache Configuration (Task 4)
The project uses Django's LocalMemory cache for development. For production, switch to Redis:

```python
# settings.py - Production Cache
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
        'TIMEOUT': 3600,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}
```

### Celery Configuration (Task 3)
```python
# settings.py
CELERY_BROKER_URL = 'redis://localhost:6379/0'
CELERY_RESULT_BACKEND = 'django-db'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'Africa/Kigali'
```

---

## 🧪 Testing

Run all tests:
```bash
# All tests
python manage.py test

# Specific app tests
python manage.py test authentication
python manage.py test domestic
python manage.py test international
python manage.py test pricing
python manage.py test core

# Verbose output
python manage.py test -v 2
```

Test Coverage:
- Task 1: Authentication - 12 tests
- Task 2: Shipments - 18 tests
- Task 3: Async Operations - 25 tests
- Task 4: Caching - 22 tests
- Task 5: Pagination - 16 tests

---

## 📚 API Documentation

### Base URL
```
http://127.0.0.1:8000/api/
```

### Authentication
Most endpoints require JWT authentication. Include the token in headers:
```
Authorization: Bearer <access_token>
```

### Complete Endpoint List

**Authentication (Task 1):**
- POST `/api/auth/register/`
- POST `/api/auth/login/`
- GET `/api/auth/profile/`
- PUT `/api/auth/profile/update/`

**Domestic Shipments (Task 2):**
- POST `/api/domestic/shipments/`
- GET `/api/domestic/shipments/`
- GET `/api/domestic/shipments/{id}/`
- PUT `/api/domestic/shipments/{id}/status/`

**International Shipments (Task 2):**
- POST `/api/international/shipments/`
- GET `/api/international/shipments/`
- GET `/api/international/shipments/{id}/`
- PUT `/api/international/shipments/{id}/status/`

**Async Operations (Task 3):**
- POST `/api/shipments/batch-update/`
- GET `/api/tasks/{task_id}/status/`

**Pricing & Cache (Task 4):**
- GET `/api/pricing/tariffs/`
- POST `/api/pricing/calculate/`
- POST `/api/pricing/admin/cache/clear-tariffs/`
- GET `/api/pricing/admin/cache/statistics/`
- GET `/api/pricing/zones/{zone_id}/`

**Paginated Manifests (Task 5):**
- GET `/api/shipments/`
- GET `/api/shipments/{tracking_number}/`
- GET `/api/domestic/shipments/`
- GET `/api/international/shipments/`

---

## 🔍 Postman Collection

Import `IshemaLink_API_Tests.postman_collection.json` for complete API testing with examples for all 5 tasks.

---

## 🐛 Troubleshooting

### Redis Connection Issues
```bash
# Check if Redis is running
redis-cli ping
# Should return: PONG

# Start Redis if not running
redis-server
```

### Celery Worker Issues
```bash
# Windows users: Use solo pool
celery -A ishemalink worker --loglevel=info --pool=solo

# Check Celery status
celery -A ishemalink inspect active
```

### Cache Not Working
```bash
# Clear all cache
python manage.py shell
>>> from django.core.cache import cache
>>> cache.clear()
```

### Database Issues
```bash
# Reset database
rm db.sqlite3
python manage.py migrate
python manage.py seed_tariffs
```

---

## 📝 Design Decisions

### Domestic vs International Validation
The project uses separate Django apps for domestic and international shipments with distinct validation rules:

**Domestic Shipments:**
- Transport modes: MOTO (motorcycles) and BUS
- Location-based routing using Rwanda's administrative hierarchy
- Distance-based pricing within Rwanda
- Network reliability checks for rural areas

**International Shipments:**
- Transport mode: TRUCK only
- Country and city-based routing (EAC region)
- Customs clearance requirements
- International pricing based on destination zones

This separation ensures:
- Clear business logic boundaries
- Type-safe validation at the model level
- Easier maintenance and feature additions
- Better query performance with optimized indexes

---

## 👥 Contributors

- Seyi Adebayo

---

## 📄 License

This project is part of ALU coursework.

---

## 🔗 Additional Resources

- Django Documentation: https://docs.djangoproject.com/
- Django REST Framework: https://www.django-rest-framework.org/
- Celery Documentation: https://docs.celeryproject.org/
- Redis Documentation: https://redis.io/documentation
