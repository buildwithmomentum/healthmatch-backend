# Dropbox Sign Integration Setup

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Environment Variables
```bash
DROPBOX_SIGN_API_KEY=test_your_api_key_here
DROPBOX_SIGN_CLIENT_ID=your_client_id_here
DROPBOX_SIGN_CONSENT_TEMPLATE_ID=your_template_id_here
PHI_ENCRYPTION_KEY=your_encryption_key_here
```

### 3. Database Migration
```bash
# Run the migration to create consent tables
alembic upgrade head
```

### 4. Create Template in Dropbox Sign Dashboard
- Log into your Dropbox Sign account
- Create a new template with merge fields:
  - `{{patient_name}}`
  - `{{patient_email}}`
  - `{{age}}`
  - `{{submission_date}}`

### 5. Populate Template in Database
```bash
python scripts/populate_consent_template.py --template-id YOUR_TEMPLATE_ID
```

### 6. Configure Webhook (Production)
- In Dropbox Sign dashboard, set webhook URL to:
  ```
  https://yourdomain.comapi/consent/webhooks/consent
  ```

### 6. Test with ngrok (Development)
```bash
# Start your API
python -m uvicorn app.main:app --reload

# In another terminal, start ngrok
ngrok http 8000

# Use the ngrok HTTPS URL as your webhook URL
```

## How It Works

1. **Patient submits intake form** → `POST /api/intake`
2. **Backend creates patient record** → Encrypted PHI stored
3. **Consent automatically triggered** → Dropbox Sign API called
4. **Patient receives email** → With signing link
5. **Patient signs document** → Webhook updates status
6. **Admin can view status** → Via patient management endpoints

## API Endpoints

- `POST api/consent/webhooks/consent` - Receives Dropbox Sign webhooks
- Patient consent status available in admin endpoints

## Merge Fields

The template supports these merge fields from patient data:
- `patient_name` - Full name from intake form
- `patient_email` - Email address from intake form  
- `submission_date` - Date form was submitted
- `age` - Patient age if provided

## Troubleshooting

### Consent not triggered
- Check DROPBOX_SIGN_API_KEY is set
- Verify template exists in database
- Check logs for encryption errors

### Webhook not working
- Verify webhook URL is accessible publicly (must use HTTPS)
- Check DROPBOX_SIGN_API_KEY is correct for HMAC signature verification
- Ensure webhook endpoint returns "Hello API Event Received" for test events
- Use ngrok for local testing with HTTPS tunnel

### Template merge fields not working
- Ensure field names match exactly in template
- Check patient PHI decryption is working
- Verify merge_fields in consent_templates table 