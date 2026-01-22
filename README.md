# Lenden Backend

Digital Baki Khata SaaS Backend for Bangladesh

## Features

- Phone-based authentication (phone + password)
- Shop management (one shop per Dokandar)
- Customer management
- Credit (Baki) entry with confirmation flow
- Payment entry with confirmation
- Ledger & balance views
- In-app notifications
- Subscription management (30-day free trial, BDT 99/month)

## Tech Stack

- Django 6.0.1
- Django REST Framework
- PostgreSQL
- JWT Authentication
- Simple MVP setup (no Docker)

## Quick Start

### Option 1: Using Start Script (Recommended)

```bash
# Make sure virtual environment is created and dependencies installed
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run the start script
./start.sh
```

### Option 2: Manual Setup

### 1. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment Variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

**Note:** By default, the project uses SQLite for easy setup. To use PostgreSQL, set `USE_POSTGRES=True` in `.env` and configure database credentials.

### 4. Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create Superuser (Optional)

```bash
python manage.py createsuperuser
```

### 6. Run Development Server

```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000/api/`

## API Endpoints

### Authentication (`/api/auth/`)

- `POST /api/auth/register/` - Register new user
- `POST /api/auth/login/` - Login user
- `POST /api/auth/token/refresh/` - Refresh JWT token
- `GET /api/auth/profile/` - Get user profile
- `PUT /api/auth/profile/update/` - Update user profile
- `GET /api/auth/notifications/` - Get user notifications
- `PUT /api/auth/notifications/<id>/read/` - Mark notification as read
- `PUT /api/auth/notifications/read-all/` - Mark all notifications as read

### Shops (`/api/shops/`)

- `GET /api/shops/` - Get shop details
- `POST /api/shops/create/` - Create shop
- `PUT /api/shops/update/` - Update shop details

### Customers (`/api/customers/`)

- `GET /api/customers/` - List all customers
- `POST /api/customers/create/` - Create customer
- `GET /api/customers/<id>/` - Get customer details
- `PUT /api/customers/<id>/update/` - Update customer

### Transactions (`/api/transactions/`)

- `POST /api/transactions/credits/create/` - Create credit entry
- `POST /api/transactions/credits/<id>/confirm/` - Confirm/reject credit entry
- `POST /api/transactions/payments/create/` - Create payment entry
- `POST /api/transactions/payments/<id>/confirm/` - Confirm/reject payment entry
- `GET /api/transactions/ledger/customer/<id>/` - Get customer ledger (shop owner)
- `GET /api/transactions/ledger/shop/` - Get shop ledger (shop owner)
- `GET /api/transactions/ledger/my/` - Get customer's own ledger
- `GET /api/transactions/ledger/pending/` - Get pending entries for confirmation

### Subscriptions (`/api/subscriptions/`)

- `GET /api/subscriptions/` - Get subscription details
- `POST /api/subscriptions/activate/` - Activate subscription

## API Request Examples

### Register User

```bash
POST /api/auth/register/
{
    "phone_number": "8801712345678",
    "password": "password123",
    "first_name": "John",
    "last_name": "Doe"
}
```

### Login

```bash
POST /api/auth/login/
{
    "phone_number": "8801712345678",
    "password": "password123"
}
```

### Create Shop

```bash
POST /api/shops/create/
Authorization: Bearer <access_token>
{
    "name": "My Grocery Shop",
    "shop_type": "grocery",
    "language": "bn"
}
```

### Create Customer

```bash
POST /api/customers/create/
Authorization: Bearer <access_token>
{
    "phone_number": "8801711111111",
    "name": "Customer Name"
}
```

### Create Credit Entry

```bash
POST /api/transactions/credits/create/
Authorization: Bearer <access_token>
{
    "customer": 1,
    "amount": "500.00",
    "date": "2024-01-15",
    "description": "Rice 10kg, Oil 2L"
}
```

### Confirm Credit Entry (Customer)

```bash
POST /api/transactions/credits/1/confirm/
Authorization: Bearer <customer_access_token>
{
    "action": "confirm"  // or "reject"
    // "rejected_reason": "Optional reason if rejecting"
}
```

## Project Structure

```
lenden_backend/
├── accounts/          # User authentication and profiles
├── shops/            # Shop management
├── customers/        # Customer management
├── transactions/     # Credit and payment entries
├── subscriptions/    # Subscription management
├── lenden/           # Main project settings
└── manage.py
```

## Notes

- MVP version - simple setup without Docker
- Phone number is the primary identifier for users
- One shop per Dokandar (MVP limitation)
- Customers use the platform for free
- 30-day free trial for shop owners
- BDT 99/month subscription after trial
- All confirmed entries are immutable
- Unconfirmed entries are not counted in balance

## Development

For development, make sure to:

1. Use PostgreSQL database
2. Set `DEBUG=True` in `.env`
3. Run migrations after model changes
4. Use Django admin at `/admin/` for data management

## License

Private project - All rights reserved

## How to Use Going Forward

• To add a package: Add it to requirements.in, then run pip-compile requirements.in --output-file requirements.txt
• To update packages: Edit requirements.in and regenerate requirements.txt
• Never edit requirements.txt manually — it's auto-generated

All packages are pinned with specific versions, so the project should run reliably even after 5–10 years. The setup uses pip-tools for
reproducible dependency management.

## Best practice workflow

During development/testing:

1. Create test migrations as needed
2. Test them locally
3. Before committing to main/production:
   • Review all migrations
   • Delete unnecessary test migrations
   • Or squash them into a single migration

Before production deployment:

     1 │# Check for unapplied migrations
     2 │python manage.py showmigrations
     3 │
     4 │# Review what will be applied
     5 │python manage.py migrate --plan
     6 │
     7 │# If you have too many migrations, squash them
     8 │python manage.py squashmigrations app_name 0001 0010

Real-world recommendation

Keep migrations in git, but:

1. Review before committing — don't commit test migrations blindly
2. Clean up before production — remove or squash test migrations
3. Use --check in CI/CD to catch missing migrations
4. Document complex migrations — add comments for non-obvious changes
