# Authentication API Documentation

**Sylva Health Oliver Backend - Authentication API**  
**Version:** 1.0  
**Status:** ✅ Active  
**Base Path:** `/api/auth`

## Table of Contents

1. [Overview](#overview)
2. [Authentication Methods](#authentication-methods)
3. [User Registration & Login](#user-registration--login)
   - [Register User](#register-user)
   - [Login (OAuth2 Token)](#login-oauth2-token)
   - [Login (JSON)](#login-json)
   - [Login (Query Parameters)](#login-query-parameters)
   - [Login (Cookies)](#login-cookies)
   - [Logout](#logout)
   - [Refresh Token](#refresh-token)
4. [User Management](#user-management)
   - [Get Current User](#get-current-user)
   - [Get Verification Status](#get-verification-status)
   - [Verify Email](#verify-email)
5. [Password Management](#password-management)
   - [Request Password Reset](#request-password-reset)
   - [Reset Password](#reset-password)
   - [Test Password Reset Email](#test-password-reset-email)
6. [Two-Factor Authentication](#two-factor-authentication)
   - [Setup 2FA](#setup-2fa)
   - [Verify 2FA](#verify-2fa)
7. [Data Models](#data-models)
8. [Error Handling](#error-handling)
9. [Security Features](#security-features)
10. [Integration Examples](#integration-examples)

---

## Overview

The Authentication API provides comprehensive user authentication, authorization, and account management capabilities. It supports multiple authentication flows, JWT tokens, HTTP-only cookies, email verification, password reset, and two-factor authentication.

### Key Features

- **🔐 Multiple Auth Methods**: OAuth2, JSON, query params, and cookie-based authentication
- **🛡️ JWT Token Management**: Secure access and refresh token handling
- **📧 Email Verification**: Optional email verification workflow
- **🔄 Password Reset**: Secure password reset via email
- **🔒 Two-Factor Authentication**: TOTP-based 2FA with QR codes
- **🍪 Cookie Support**: HTTP-only cookies for web applications
- **📊 Comprehensive Audit**: All authentication events are logged
- **⚡ Rate Limiting**: Protection against brute force attacks

### Supported User Roles

- **`USER`**: Standard user with basic access
- **`ADMIN`**: Administrator with full system access
- **`SPONSOR`**: Sponsor with trial management access

---

## Authentication Methods

The API supports multiple authentication flows:

1. **JWT Bearer Token**: `Authorization: Bearer {access_token}`
2. **HTTP-Only Cookies**: Automatically managed by the browser
3. **Public Endpoints**: Registration, login, and password reset

---

## User Registration & Login

### Register User

**Endpoint:** `POST /api/auth/register`  
**Description:** Creates a new user account with optional email verification  
**Authentication:** None required  
**Rate Limit:** 5 requests per minute

#### Request Body

```json
{
  "first_name": "string",
  "last_name": "string",
  "email": "string",
  "password": "string",
  "role": "USER | ADMIN | SPONSOR (optional, defaults to USER)"
}
```

#### Response

**Status:** `201 Created`

```json
{
  "id": "uuid",
  "first_name": "string",
  "last_name": "string",
  "email": "string",
  "role": "USER",
  "is_active": true,
  "is_user_confirmed": false,
  "created_at": "datetime",
  "user_data": {
    "message": "Registration successful. Please check your email for verification instructions."
  }
}
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "John",
    "last_name": "Doe",
    "email": "john.doe@example.com",
    "password": "securePassword123",
    "role": "USER"
  }'
```

---

### Login (OAuth2 Token)

**Endpoint:** `POST /api/auth/token`  
**Description:** Standard OAuth2 token authentication using form data  
**Authentication:** None required  
**Rate Limit:** 10 requests per minute

#### Request Body (Form Data)

```
username=user@example.com
password=securePassword123
twofa_token=123456 (optional)
```

#### Response

**Status:** `200 OK`

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=john.doe@example.com&password=securePassword123"
```

---

### Login (JSON)

**Endpoint:** `POST /api/auth/token-json`  
**Description:** JSON-based authentication for API clients  
**Authentication:** None required  
**Rate Limit:** 10 requests per minute

#### Request Body

```json
{
  "email": "string",
  "password": "string",
  "twofa_token": "string (optional)"
}
```

#### Response

**Status:** `200 OK`

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/auth/token-json" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john.doe@example.com",
    "password": "securePassword123"
  }'
```

---

### Login (Query Parameters)

**Endpoint:** `POST /api/auth/token-query`  
**Description:** Authentication using URL query parameters  
**Authentication:** None required  
**Rate Limit:** 10 requests per minute

#### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `email` | string | Yes | User's email address |
| `password` | string | Yes | User's password |
| `twofa_token` | string | No | Two-factor authentication token |

#### Response

**Status:** `200 OK`

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/auth/token-query?email=john.doe@example.com&password=securePassword123" \
  -H "accept: application/json" \
  -d ''
```

---

### Login (Cookies)

**Endpoint:** `POST /api/auth/login`  
**Description:** Cookie-based authentication for web applications  
**Authentication:** None required  
**Rate Limit:** 10 requests per minute

#### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `email` | string | Yes | User's email address |
| `password` | string | Yes | User's password |
| `twofa_token` | string | No | Two-factor authentication token |

#### Response

**Status:** `200 OK`

Sets HTTP-only cookies for session management.

```json
{
  "success": true,
  "message": "Login successful"
}
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/auth/login?email=john.doe@example.com&password=securePassword123" \
  -H "accept: application/json" \
  -c cookies.txt \
  -d ''
```

---

### Logout

**Endpoint:** `POST /api/auth/logout`  
**Description:** Clears authentication cookies and invalidates session  
**Authentication:** None required

#### Response

**Status:** `200 OK`

```json
{
  "success": true,
  "message": "Logout successful"
}
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/auth/logout" \
  -b cookies.txt \
  -c cookies.txt
```

---

### Refresh Token

**Endpoint:** `POST /api/auth/refresh`  
**Description:** Refreshes expired access tokens using refresh token  
**Authentication:** Refresh token required  
**Rate Limit:** 10 requests per minute

#### Request Body (Optional)

```json
{
  "refresh_token": "string (optional if using cookies)"
}
```

#### Response

**Status:** `200 OK`

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

#### Example Request

```bash
# Using cookies
curl -X POST "http://localhost:8000/api/auth/refresh" \
  -b cookies.txt \
  -c cookies.txt

# Using request body
curl -X POST "http://localhost:8000/api/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "your_refresh_token_here"
  }'
```

---

## User Management

### Get Current User

**Endpoint:** `GET /api/auth/me`  
**Description:** Retrieves current authenticated user profile  
**Authentication:** JWT Bearer token required

#### Response

**Status:** `200 OK`

```json
{
  "id": "uuid",
  "first_name": "string",
  "last_name": "string",
  "email": "string",
  "role": "USER | ADMIN | SPONSOR",
  "is_active": true,
  "is_user_confirmed": true,
  "created_at": "datetime",
  "user_data": {}
}
```

#### Example Request

```bash
curl -X GET "http://localhost:8000/api/auth/me" \
  -H "Authorization: Bearer your_access_token_here"
```

---

### Get Verification Status

**Endpoint:** `GET /api/auth/verification-status`  
**Description:** Checks email verification status of current user  
**Authentication:** JWT Bearer token required

#### Response

**Status:** `200 OK`

```json
{
  "is_verified": true,
  "verification_required": true
}
```

#### Example Request

```bash
curl -X GET "http://localhost:8000/api/auth/verification-status" \
  -H "Authorization: Bearer your_access_token_here"
```

---

### Verify Email

**Endpoint:** `GET /api/auth/verify-email`  
**Description:** Verifies user email using verification token  
**Authentication:** None required  
**Rate Limit:** 10 requests per minute

#### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `token` | string | Yes | Email verification token |

#### Response

**Status:** `200 OK`

```json
{
  "message": "Email verified successfully"
}
```

#### Example Request

```bash
curl -X GET "http://localhost:8000/api/auth/verify-email?token=verification_token_here"
```

---

## Password Management

### Request Password Reset

**Endpoint:** `POST /api/auth/reset-password/request`  
**Description:** Initiates password reset process by sending reset email  
**Authentication:** None required

#### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `email` | string | Yes | Email address for password reset |

#### Response

**Status:** `200 OK`

```json
{
  "message": "If an account with that email exists, a password reset link has been sent."
}
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/auth/reset-password/request?email=john.doe@example.com"
```

---

### Reset Password

**Endpoint:** `POST /api/auth/reset-password`  
**Description:** Resets user password using reset token  
**Authentication:** None required

#### Request Body

```json
{
  "token": "string",
  "new_password": "string"
}
```

#### Response

**Status:** `200 OK`

```json
{
  "message": "Password reset successfully"
}
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/auth/reset-password" \
  -H "Content-Type: application/json" \
  -d '{
    "token": "reset_token_here",
    "new_password": "newSecurePassword123"
  }'
```

---

### Test Password Reset Email

**Endpoint:** `GET /api/auth/test/reset-password-email`  
**Description:** Development endpoint for testing password reset emails  
**Authentication:** None required

#### Response

**Status:** `200 OK`

```json
{
  "message": "Test password reset email sent to test@example.com",
  "reset_link": "http://localhost:3000/auth/reset-password?token=test-token-12345"
}
```

#### Example Request

```bash
curl -X GET "http://localhost:8000/api/auth/test/reset-password-email"
```

---

## Two-Factor Authentication

### Setup 2FA

**Endpoint:** `POST /api/auth/2fa/setup`  
**Description:** Initializes two-factor authentication for the user  
**Authentication:** JWT Bearer token required

#### Response

**Status:** `200 OK`

```json
{
  "message": "2FA setup successful",
  "secret": "base32_secret_string",
  "qr_code": "data:image/png;base64,..."
}
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/auth/2fa/setup" \
  -H "Authorization: Bearer your_access_token_here"
```

---

### Verify 2FA

**Endpoint:** `POST /api/auth/2fa/verify`  
**Description:** Verifies two-factor authentication token  
**Authentication:** JWT Bearer token required

#### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `token` | string | Yes | 6-digit 2FA token from authenticator app |

#### Response

**Status:** `200 OK`

```json
{
  "message": "2FA verification successful"
}
```

#### Example Request

```bash
curl -X POST "http://localhost:8000/api/auth/2fa/verify?token=123456" \
  -H "Authorization: Bearer your_access_token_here"
```

---

## Data Models

### UserCreate

```json
{
  "first_name": "string",
  "last_name": "string",
  "email": "string (email format)",
  "password": "string (min 8 characters)",
  "role": "USER | ADMIN | SPONSOR (optional, defaults to USER)"
}
```

### UserResponse

```json
{
  "id": "uuid",
  "first_name": "string",
  "last_name": "string",
  "email": "string",
  "role": "USER | ADMIN | SPONSOR",
  "is_active": "boolean",
  "is_user_confirmed": "boolean",
  "created_at": "datetime",
  "user_data": "object (optional)"
}
```

### LoginRequest

```json
{
  "email": "string",
  "password": "string",
  "twofa_token": "string (optional)"
}
```

### TokenResponse

```json
{
  "access_token": "string",
  "refresh_token": "string (optional)",
  "token_type": "bearer"
}
```

### RefreshTokenResponse

```json
{
  "access_token": "string",
  "token_type": "bearer"
}
```

### LogoutResponse

```json
{
  "success": "boolean",
  "message": "string"
}
```

### ResetPasswordVerify

```json
{
  "token": "string",
  "new_password": "string (min 8 characters)"
}
```

### TwoFASetupResponse

```json
{
  "message": "string",
  "secret": "string",
  "qr_code": "string (base64 encoded PNG)"
}
```

---

## Error Handling

### Common Error Responses

#### 400 Bad Request
```json
{
  "detail": "Invalid credentials"
}
```

#### 401 Unauthorized
```json
{
  "detail": "Not authenticated"
}
```

#### 403 Forbidden
```json
{
  "detail": "Not enough permissions"
}
```

#### 404 Not Found
```json
{
  "detail": "User not found"
}
```

#### 422 Validation Error
```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": ["body", "password"],
      "msg": "String should have at least 8 characters",
      "input": "short"
    }
  ]
}
```

#### 429 Rate Limit Exceeded
```json
{
  "detail": "Rate limit exceeded"
}
```

#### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

### Specific Error Cases

#### Invalid Credentials
```json
{
  "detail": "Invalid credentials"
}
```

#### Email Already Registered
```json
{
  "detail": "Email already registered"
}
```

#### 2FA Token Required
```json
{
  "detail": "Two-factor authentication token required"
}
```

#### Invalid 2FA Token
```json
{
  "detail": "Invalid two-factor authentication token"
}
```

#### Token Expired
```json
{
  "detail": "Token has expired"
}
```

---

## Security Features

### Authentication Security

- **Password Hashing**: Bcrypt with configurable salt rounds
- **JWT Tokens**: RS256 algorithm with configurable expiration
- **Rate Limiting**: Brute force protection on auth endpoints
- **Input Validation**: Comprehensive validation of all inputs
- **SQL Injection Protection**: Parameterized queries and ORM

### Session Management

- **HTTP-Only Cookies**: Secure cookie-based sessions for web apps
- **Token Refresh**: Automatic token refresh for long-lived sessions
- **Session Invalidation**: Proper logout with cookie clearing
- **CSRF Protection**: Built-in CSRF protection for cookie auth

### Email Security

- **Email Verification**: Optional email verification workflow
- **Password Reset**: Secure token-based password reset
- **Rate Limited**: Email sending is rate limited to prevent abuse
- **Token Expiration**: All email tokens have configurable expiration

### Two-Factor Authentication

- **TOTP Standard**: RFC 6238 compliant TOTP implementation
- **QR Code Generation**: Automatic QR code generation for easy setup
- **Backup Codes**: Support for backup codes (future enhancement)
- **Rate Limited**: 2FA verification is rate limited

### Audit Logging

All authentication events are automatically logged:

- **Login/Logout**: All authentication attempts
- **Registration**: New user account creation
- **Password Changes**: Password reset operations
- **2FA Events**: Setup and verification attempts
- **Token Operations**: Token refresh and validation
- **Failed Attempts**: All failed authentication attempts

---

## Integration Examples

### 1. Frontend Web Application (JavaScript)

```javascript
class AuthService {
  constructor(baseURL = 'http://localhost:8000/api/auth') {
    this.baseURL = baseURL;
  }

  // Cookie-based authentication for web apps
  async login(email, password, twofaToken = null) {
    const params = new URLSearchParams({
      email,
      password,
      ...(twofaToken && { twofa_token: twofaToken })
    });

    const response = await fetch(`${this.baseURL}/login?${params}`, {
      method: 'POST',
      credentials: 'include', // Include cookies
      headers: {
        'accept': 'application/json'
      }
    });

    if (!response.ok) {
      throw new Error(`Login failed: ${response.status}`);
    }

    return await response.json();
  }

  async logout() {
    const response = await fetch(`${this.baseURL}/logout`, {
      method: 'POST',
      credentials: 'include'
    });

    return await response.json();
  }

  async getCurrentUser() {
    const response = await fetch(`${this.baseURL}/me`, {
      credentials: 'include'
    });

    if (!response.ok) {
      throw new Error(`Failed to get user: ${response.status}`);
    }

    return await response.json();
  }

  async refreshToken() {
    const response = await fetch(`${this.baseURL}/refresh`, {
      method: 'POST',
      credentials: 'include'
    });

    return await response.json();
  }
}

// Usage
const auth = new AuthService();

try {
  const result = await auth.login('user@example.com', 'password123');
  console.log('Login successful:', result);
  
  const user = await auth.getCurrentUser();
  console.log('Current user:', user);
} catch (error) {
  console.error('Authentication failed:', error);
}
```

### 2. API Client (Python)

```python
import requests
from typing import Optional, Dict, Any

class AuthClient:
    def __init__(self, base_url: str = "http://localhost:8000/api/auth"):
        self.base_url = base_url
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None

    def register(self, first_name: str, last_name: str, email: str, 
                password: str, role: str = "USER") -> Dict[str, Any]:
        """Register a new user"""
        response = requests.post(f"{self.base_url}/register", json={
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "password": password,
            "role": role
        })
        response.raise_for_status()
        return response.json()

    def login(self, email: str, password: str, 
              twofa_token: Optional[str] = None) -> Dict[str, Any]:
        """Login and store tokens"""
        data = {
            "email": email,
            "password": password
        }
        if twofa_token:
            data["twofa_token"] = twofa_token

        response = requests.post(f"{self.base_url}/token-json", json=data)
        response.raise_for_status()
        
        tokens = response.json()
        self.access_token = tokens["access_token"]
        self.refresh_token = tokens["refresh_token"]
        
        return tokens

    def get_headers(self) -> Dict[str, str]:
        """Get authorization headers"""
        if not self.access_token:
            raise ValueError("Not authenticated - no access token")
        
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

    def get_current_user(self) -> Dict[str, Any]:
        """Get current user profile"""
        response = requests.get(
            f"{self.base_url}/me",
            headers=self.get_headers()
        )
        response.raise_for_status()
        return response.json()

    def refresh_access_token(self) -> Dict[str, Any]:
        """Refresh access token"""
        if not self.refresh_token:
            raise ValueError("No refresh token available")

        response = requests.post(f"{self.base_url}/refresh", json={
            "refresh_token": self.refresh_token
        })
        response.raise_for_status()
        
        tokens = response.json()
        self.access_token = tokens["access_token"]
        
        return tokens

    def setup_2fa(self) -> Dict[str, Any]:
        """Setup two-factor authentication"""
        response = requests.post(
            f"{self.base_url}/2fa/setup",
            headers=self.get_headers()
        )
        response.raise_for_status()
        return response.json()

    def verify_2fa(self, token: str) -> Dict[str, Any]:
        """Verify 2FA token"""
        response = requests.post(
            f"{self.base_url}/2fa/verify",
            headers=self.get_headers(),
            params={"token": token}
        )
        response.raise_for_status()
        return response.json()

# Usage
client = AuthClient()

# Register new user
user = client.register(
    first_name="John",
    last_name="Doe", 
    email="john@example.com",
    password="securePassword123"
)

# Login
tokens = client.login("john@example.com", "securePassword123")
print(f"Access token: {tokens['access_token']}")

# Get user profile
profile = client.get_current_user()
print(f"User: {profile['first_name']} {profile['last_name']}")

# Setup 2FA
twofa_setup = client.setup_2fa()
print(f"2FA Secret: {twofa_setup['secret']}")
```

### 3. Mobile App Integration (React Native/Expo)

```typescript
import AsyncStorage from '@react-native-async-storage/async-storage';

interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

class MobileAuthService {
  private baseURL = 'http://localhost:8000/api/auth';
  private accessToken: string | null = null;
  private refreshToken: string | null = null;

  constructor() {
    this.loadTokensFromStorage();
  }

  private async loadTokensFromStorage() {
    try {
      const accessToken = await AsyncStorage.getItem('access_token');
      const refreshToken = await AsyncStorage.getItem('refresh_token');
      
      this.accessToken = accessToken;
      this.refreshToken = refreshToken;
    } catch (error) {
      console.error('Failed to load tokens from storage:', error);
    }
  }

  private async saveTokensToStorage(tokens: AuthTokens) {
    try {
      await AsyncStorage.setItem('access_token', tokens.access_token);
      await AsyncStorage.setItem('refresh_token', tokens.refresh_token);
      
      this.accessToken = tokens.access_token;
      this.refreshToken = tokens.refresh_token;
    } catch (error) {
      console.error('Failed to save tokens to storage:', error);
    }
  }

  async login(email: string, password: string, twofaToken?: string): Promise<AuthTokens> {
    const requestBody = {
      email,
      password,
      ...(twofaToken && { twofa_token: twofaToken })
    };

    const response = await fetch(`${this.baseURL}/token-json`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(requestBody),
    });

    if (!response.ok) {
      throw new Error(`Login failed: ${response.status}`);
    }

    const tokens: AuthTokens = await response.json();
    await this.saveTokensToStorage(tokens);
    
    return tokens;
  }

  async logout() {
    try {
      await AsyncStorage.removeItem('access_token');
      await AsyncStorage.removeItem('refresh_token');
      
      this.accessToken = null;
      this.refreshToken = null;
    } catch (error) {
      console.error('Failed to clear tokens:', error);
    }
  }

  private getAuthHeaders() {
    if (!this.accessToken) {
      throw new Error('No access token available');
    }

    return {
      'Authorization': `Bearer ${this.accessToken}`,
      'Content-Type': 'application/json',
    };
  }

  async getCurrentUser() {
    const response = await fetch(`${this.baseURL}/me`, {
      headers: this.getAuthHeaders(),
    });

    if (!response.ok) {
      if (response.status === 401) {
        // Try to refresh token
        await this.refreshAccessToken();
        // Retry request
        return this.getCurrentUser();
      }
      throw new Error(`Failed to get user: ${response.status}`);
    }

    return await response.json();
  }

  async refreshAccessToken(): Promise<AuthTokens> {
    if (!this.refreshToken) {
      throw new Error('No refresh token available');
    }

    const response = await fetch(`${this.baseURL}/refresh`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        refresh_token: this.refreshToken
      }),
    });

    if (!response.ok) {
      // Refresh failed, user needs to login again
      await this.logout();
      throw new Error('Session expired, please login again');
    }

    const tokens: AuthTokens = await response.json();
    await this.saveTokensToStorage(tokens);
    
    return tokens;
  }

  isAuthenticated(): boolean {
    return this.accessToken !== null;
  }
}

// Usage in React Native component
const authService = new MobileAuthService();

export default function LoginScreen() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  const handleLogin = async () => {
    try {
      const tokens = await authService.login(email, password);
      console.log('Login successful');
      
      const user = await authService.getCurrentUser();
      console.log('User:', user);
      
      // Navigate to main app
    } catch (error) {
      console.error('Login failed:', error);
    }
  };

  return (
    // Your login UI components
  );
}
```

---

## Authentication Flow Examples

### Standard Registration and Login Flow

```bash
# 1. Register new user
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "John",
    "last_name": "Doe",
    "email": "john@example.com",
    "password": "securePassword123"
  }'

# 2. Verify email (if verification enabled)
curl -X GET "http://localhost:8000/api/auth/verify-email?token=verification_token"

# 3. Login to get tokens
curl -X POST "http://localhost:8000/api/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=john@example.com&password=securePassword123"

# 4. Use access token to access protected resources
curl -X GET "http://localhost:8000/api/auth/me" \
  -H "Authorization: Bearer {access_token}"

# 5. Refresh token when needed
curl -X POST "http://localhost:8000/api/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "{refresh_token}"}'
```

### Password Reset Flow

```bash
# 1. Request password reset
curl -X POST "http://localhost:8000/api/auth/reset-password/request?email=john@example.com"

# 2. Reset password using token from email
curl -X POST "http://localhost:8000/api/auth/reset-password" \
  -H "Content-Type: application/json" \
  -d '{
    "token": "reset_token_from_email",
    "new_password": "newSecurePassword123"
  }'

# 3. Login with new password
curl -X POST "http://localhost:8000/api/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=john@example.com&password=newSecurePassword123"
```

### Two-Factor Authentication Setup

```bash
# 1. Login normally first
curl -X POST "http://localhost:8000/api/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=john@example.com&password=securePassword123"

# 2. Setup 2FA
curl -X POST "http://localhost:8000/api/auth/2fa/setup" \
  -H "Authorization: Bearer {access_token}"
# Response includes QR code and secret

# 3. Verify 2FA setup
curl -X POST "http://localhost:8000/api/auth/2fa/verify?token=123456" \
  -H "Authorization: Bearer {access_token}"

# 4. Future logins require 2FA token
curl -X POST "http://localhost:8000/api/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=john@example.com&password=securePassword123&twofa_token=123456"
```

---

## Best Practices

### 1. Token Management
- Store tokens securely (Keychain on iOS, Keystore on Android, HttpOnly cookies for web)
- Implement automatic token refresh logic
- Handle token expiration gracefully
- Never store tokens in plain text or local storage on web

### 2. Error Handling
- Implement comprehensive error handling for all auth flows
- Provide user-friendly error messages
- Log authentication errors for security monitoring
- Handle network failures and timeouts

### 3. Security
- Always use HTTPS in production
- Implement proper rate limiting on client side
- Use secure storage mechanisms for tokens
- Validate inputs on both client and server side
- Monitor for suspicious authentication patterns

### 4. User Experience
- Provide clear feedback for all authentication steps
- Implement proper loading states during auth operations
- Support remember me functionality with refresh tokens
- Guide users through 2FA setup with clear instructions

### 5. Testing
- Test all authentication flows thoroughly
- Include edge cases like expired tokens and network failures
- Test 2FA setup and verification flows
- Verify proper session cleanup on logout

---

## Conclusion

The Authentication API provides a comprehensive, secure, and flexible authentication system supporting multiple authentication methods, robust security features, and excellent developer experience. With support for JWT tokens, HTTP-only cookies, two-factor authentication, and comprehensive audit logging, it meets the needs of both web applications and mobile apps while maintaining HIPAA compliance and security best practices.

All authentication events are automatically logged for security monitoring and compliance purposes, ensuring complete audit trails for user access and authentication activities. 