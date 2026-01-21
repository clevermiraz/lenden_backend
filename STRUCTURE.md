# Lenden Backend Structure

This backend follows the exact same structure as amal-backend for consistency and maintainability.

## Directory Structure

```
lenden_backend/
├── api/                          # All API-related code (like amal-backend)
│   ├── __init__.py
│   ├── urls.py                   # Main API URL router
│   ├── accounts/                # Accounts API
│   │   ├── __init__.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── shops/                    # Shops API
│   │   ├── __init__.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── customers/                # Customers API
│   │   ├── __init__.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── transactions/            # Transactions API
│   │   ├── __init__.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── urls.py
│   └── subscriptions/           # Subscriptions API
│       ├── __init__.py
│       ├── serializers.py
│       ├── views.py
│       └── urls.py
├── accounts/                     # Accounts app (models, admin, migrations)
│   ├── models.py
│   ├── admin.py
│   └── migrations/
├── shops/                        # Shops app (models, admin, migrations)
│   ├── models.py
│   ├── admin.py
│   └── migrations/
├── customers/                    # Customers app (models, admin, migrations)
│   ├── models.py
│   ├── admin.py
│   └── migrations/
├── transactions/                 # Transactions app (models, admin, migrations)
│   ├── models.py
│   ├── admin.py
│   └── migrations/
├── subscriptions/                # Subscriptions app (models, admin, migrations)
│   ├── models.py
│   ├── admin.py
│   └── migrations/
├── utils/                        # Utility functions
│   ├── __init__.py
│   └── pagination.py
├── lenden/                       # Main project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── manage.py
```

## Key Patterns (Matching amal-backend)

### 1. API Organization
- All API code is in `api/` directory
- Each app has its own subdirectory in `api/`
- Each API app contains: `serializers.py`, `views.py`, `urls.py`

### 2. URL Routing
- Main `lenden/urls.py` includes `api.urls`
- `api/urls.py` includes all app-specific URLs
- Each app's `api/*/urls.py` defines its endpoints

### 3. Models vs API
- **Models**: Stay in original app directories (`accounts/models.py`)
- **API**: Moved to `api/` directory (`api/accounts/views.py`)
- **Admin**: Stays in original app directories (`accounts/admin.py`)

### 4. Imports Pattern
- API views import models: `from accounts.models import User`
- API serializers import models: `from accounts.models import User`
- Cross-app serializers: `from api.customers.serializers import CustomerSerializer`

### 5. Views Pattern
- Use `APIView` class-based views (like amal-backend)
- Use `@api_view` decorator for function-based views
- Import logging: `logger = logging.getLogger(__name__)`
- Use `transaction.atomic()` for database operations

### 6. Serializers Pattern
- Separate serializers for create/update/list operations
- Use `SerializerMethodField` for computed fields
- Include camelCase aliases for frontend compatibility

## URL Structure

```
/api/auth/...          → api/accounts/urls.py
/api/shops/...          → api/shops/urls.py
/api/customers/...      → api/customers/urls.py
/api/transactions/...    → api/transactions/urls.py
/api/subscriptions/...  → api/subscriptions/urls.py
```

## Code Style

- Follow Django REST Framework patterns
- Use class-based views where appropriate
- Use function-based views with `@api_view` decorator
- Consistent error handling with proper HTTP status codes
- Logging for debugging: `logger.error()`, `logger.info()`
- Transaction management for data integrity

## Differences from amal-backend (MVP Simplifications)

1. **No Celery**: No async task processing (for MVP)
2. **No Redis**: No caching layer (for MVP)
3. **No Channels**: No WebSocket support (for MVP)
4. **No OTP**: Phone + password only (OTP ready for future)
5. **No SMS Gateway**: In-app notifications only (for MVP)
6. **No AWS S3**: Local media storage (for MVP)
7. **No Docker**: Simple setup (for MVP)

## Adding New Features

When adding new features:

1. **Create Model**: Add to appropriate app's `models.py`
2. **Create Admin**: Add to app's `admin.py`
3. **Create API**: Add to `api/{app_name}/`
   - `serializers.py` - Data serialization
   - `views.py` - API endpoints
   - `urls.py` - URL routing
4. **Update URLs**: Add to `api/{app_name}/urls.py` and `api/urls.py`

This structure ensures consistency and makes the codebase easy to navigate and maintain.
