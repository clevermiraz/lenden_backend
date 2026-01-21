# Frontend Integration Guide

## Overview

The backend has been updated to match the frontend's expected API structure. The frontend uses camelCase field names, and the backend now accepts both camelCase and snake_case for compatibility.

## API Service File

An API service file has been created at `/Users/mirazhossain/Documents/Programming/My Projects/lenden/src/lib/api.ts` that provides all the necessary functions to interact with the backend.

## Environment Setup

1. **Backend**: Create a `.env` file in the backend directory:
```bash
cd lenden_backend
cp .env.example .env
# Edit .env with your settings
```

2. **Frontend**: Create a `.env.local` file in the frontend directory:
```bash
cd lenden
cp .env.example .env.local
# Set NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

## Field Name Mapping

The backend now accepts both formats:

| Frontend (camelCase) | Backend (snake_case) | Notes |
|---------------------|---------------------|-------|
| `phone` | `phone_number` | Both accepted |
| `customerId` | `customer_id` | Both accepted |
| `shopName` | `name` | For shop creation |
| `method` | `payment_method` | For payment entries |
| `createdAt` | `created_at` | In responses |
| `confirmedAt` | `confirmed_at` | In responses |

## API Endpoints Summary

### Authentication
- `POST /api/auth/register/` - Register new user
- `POST /api/auth/login/` - Login user
- `GET /api/auth/profile/` - Get user profile
- `PUT /api/auth/profile/update/` - Update profile

### Shops
- `GET /api/shops/` - Get shop details
- `POST /api/shops/create/` - Create shop
- `PUT /api/shops/update/` - Update shop

### Customers
- `GET /api/customers/` - List customers
- `POST /api/customers/create/` - Create customer
- `GET /api/customers/<id>/` - Get customer
- `PUT /api/customers/<id>/update/` - Update customer

### Transactions
- `POST /api/transactions/credits/create/` - Create credit entry
- `POST /api/transactions/credits/<id>/confirm/` - Confirm/reject credit
- `POST /api/transactions/payments/create/` - Create payment entry
- `POST /api/transactions/payments/<id>/confirm/` - Confirm/reject payment
- `GET /api/transactions/ledger/customer/<id>/` - Customer ledger (shop owner)
- `GET /api/transactions/ledger/shop/` - Shop ledger
- `GET /api/transactions/ledger/my/` - Customer's own ledger
- `GET /api/transactions/ledger/pending/` - Pending entries

### Notifications
- `GET /api/auth/notifications/` - List notifications
- `PUT /api/auth/notifications/<id>/read/` - Mark as read
- `PUT /api/auth/notifications/read-all/` - Mark all as read

### Subscriptions
- `GET /api/subscriptions/` - Get subscription
- `POST /api/subscriptions/activate/` - Activate subscription

## Usage Example

Replace the dummy data in `AppContext.tsx` with actual API calls:

```typescript
import { authAPI, shopAPI, customerAPI, transactionAPI } from '@/lib/api';

// In your login function:
const login = async (phone: string, password: string) => {
  try {
    const response = await authAPI.login(phone, password);
    setIsAuthenticated(true);
    setUserProfile(response.user);
    // ... rest of your logic
  } catch (error) {
    toast.error('Login failed');
  }
};

// In your addBaki function:
const addBaki = async (customerId: string, amount: number, description?: string) => {
  try {
    const entry = await transactionAPI.createCreditEntry(
      parseInt(customerId),
      amount,
      description
    );
    // Update local state
  } catch (error) {
    toast.error('Failed to add baki');
  }
};
```

## Authentication Flow

1. User registers/logs in → tokens stored in localStorage
2. All subsequent requests include `Authorization: Bearer <token>` header
3. On 401 error → redirect to login page

## Important Notes

1. **Phone Number Format**: Backend accepts phone numbers in format `01XXXXXXXXX` (Bangladeshi format)
2. **Balance Calculation**: Only confirmed entries count toward balance
3. **One Shop Per User**: MVP limitation - one shop per Dokandar account
4. **Free Trial**: 30 days free trial automatically created on registration
5. **Customer Accounts**: Customers are automatically created as users when added

## Testing

1. Start backend:
```bash
cd lenden_backend
source venv/bin/activate
python manage.py runserver
```

2. Start frontend:
```bash
cd lenden
npm run dev
```

3. Test registration/login flow
4. Test shop creation
5. Test customer management
6. Test credit/payment entries

## Troubleshooting

- **CORS Errors**: Make sure `CORS_ALLOW_ALL_ORIGINS = True` in backend settings
- **401 Errors**: Check if token is being sent in headers
- **Field Name Errors**: Ensure using camelCase in frontend requests
- **Connection Errors**: Verify `NEXT_PUBLIC_API_URL` is set correctly
