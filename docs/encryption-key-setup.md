# Encryption Key Setup Guide

This document explains how to generate and manage the encryption key for the Sylva Health backend system, which is used to encrypt sensitive patient PHI (Protected Health Information) data.

## Overview

The Sylva Health backend uses Fernet encryption (part of the `cryptography` library) to encrypt sensitive patient data before storing it in the database. This ensures that PHI data is protected at rest.

## Key Generation Methods

### Key Generation

Generate a new encryption key using Python:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

This will output a base64-encoded key like:
```
gAAAAABhZQqE5Y2V8n9mK3jN4vF7xW8sR1tB6uH9pL2mQ3xV5nR8wA==
```
