import os
import requests
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from app.utils.config import get_settings

logger = logging.getLogger(__name__)

class DropboxSignClient:
    def __init__(self):
        self.api_key = os.getenv("DROPBOX_SIGN_API_KEY")
        self.base_url = os.getenv("DROPBOX_SIGN_BASE_URL", "https://api.hellosign.com/v3")
        self.headers = {
            "Content-Type": "application/json"
        }
        # Use proper basic auth tuple for requests
        self.auth = (self.api_key, '')
        
        if not self.api_key:
            logger.error("DROPBOX_SIGN_API_KEY not found in environment variables")
            raise ValueError("Dropbox Sign API key is required")
    
    # === TEMPLATE MANAGEMENT METHODS ===
    
    def list_templates(self, account_id: Optional[str] = None, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        """
        List all accessible templates
        
        Args:
            account_id: Optional account ID to filter templates
            page: Page number (1-based)
            page_size: Number of templates per page (max 100)
        
        Returns:
            Dict containing templates list and pagination info
        """
        url = f"{self.base_url}/template/list"
        
        params = {
            "page": page,
            "page_size": min(page_size, 100)  # API limit is 100
        }
        
        if account_id:
            params["account_id"] = account_id
        
        try:
            response = requests.get(url, headers=self.headers, auth=self.auth, params=params)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Retrieved {len(result.get('templates', []))} templates")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to list templates: {str(e)}")
            raise
    
    def get_template(self, template_id: str) -> Dict[str, Any]:
        """
        Get template details by ID
        
        Args:
            template_id: The template ID to retrieve
        
        Returns:
            Dict containing template details
        """
        url = f"{self.base_url}/template/{template_id}"
        
        try:
            response = requests.get(url, headers=self.headers, auth=self.auth)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Retrieved template: {result.get('template', {}).get('title', 'Unknown')}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get template {template_id}: {str(e)}")
            raise
    
    def delete_template(self, template_id: str) -> Dict[str, Any]:
        """
        Delete a template permanently
        
        Args:
            template_id: The template ID to delete
        
        Returns:
            Dict containing deletion confirmation
        """
        url = f"{self.base_url}/template/delete/{template_id}"
        
        try:
            response = requests.post(url, headers=self.headers, auth=self.auth)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Successfully deleted template: {template_id}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to delete template {template_id}: {str(e)}")
            raise
    
    def get_template_files(self, template_id: str, file_type: str = "pdf") -> bytes:
        """
        Download template files as binary data
        
        Args:
            template_id: The template ID
            file_type: File type (pdf, zip)
        
        Returns:
            Binary file content
        """
        url = f"{self.base_url}/template/files/{template_id}"
        
        try:
            response = requests.get(
                url, 
                headers=self.headers,
                auth=self.auth,
                params={"file_type": file_type}
            )
            response.raise_for_status()
            
            logger.info(f"Downloaded template files for {template_id}")
            return response.content
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to download template files for {template_id}: {str(e)}")
            raise
    
    def get_template_files_as_data_uri(self, template_id: str) -> Dict[str, Any]:
        """
        Get template files as base64 encoded data URI (PDFs only)
        
        Args:
            template_id: The template ID
        
        Returns:
            Dict containing data_uri with base64 encoded file
        """
        url = f"{self.base_url}/template/files_as_data_uri/{template_id}"
        
        try:
            response = requests.get(url, headers=self.headers, auth=self.auth)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Retrieved template data URI for {template_id}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get template data URI for {template_id}: {str(e)}")
            raise
    
    def get_template_files_as_file_url(self, template_id: str) -> Dict[str, Any]:
        """
        Get template files as downloadable URL (PDFs only)
        
        Args:
            template_id: The template ID
        
        Returns:
            Dict containing file_url for downloading
        """
        url = f"{self.base_url}/template/files_as_file_url/{template_id}"
        
        try:
            response = requests.get(url, headers=self.headers, auth=self.auth)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Retrieved template file URL for {template_id}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get template file URL for {template_id}: {str(e)}")
            raise
    
    # === SIGNATURE REQUEST METHODS ===
    
    def send_signature_request_with_template(
        self, 
        template_id: str,
        signer_email: str,
        signer_name: str,
        subject: str = "Please sign this document",
        message: str = "Please review and sign this consent form.",
        custom_fields: Optional[Dict[str, str]] = None,
        test_mode: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Send signature request using template"""
        
        # Use configuration setting if test_mode not explicitly provided
        if test_mode is None:
            test_mode = get_settings().DROPBOX_SIGN_TEST_MODE
        
        # Debug logging
        logger.info(f"DROPBOX_SIGN_TEST_MODE from config: {get_settings().DROPBOX_SIGN_TEST_MODE}")
        logger.info(f"test_mode being used: {test_mode}")
        logger.info(f"API Key (first 10 chars): {self.api_key[:10]}...")
        logger.info(f"Base URL: {self.base_url}")
        
        url = f"{self.base_url}/signature_request/send_with_template"
        
        # Get template details to find the correct signer role
        try:
            template_details = self.get_template(template_id)
            signer_roles = template_details.get('template', {}).get('signer_roles', [])
            if signer_roles:
                role_name = signer_roles[0].get('name', 'Signer')
                logger.info(f"Using template signer role: {role_name}")
            else:
                role_name = 'Signer'  # Default fallback
                logger.warning(f"No signer roles found in template {template_id}, using default 'Signer'")
        except Exception as e:
            logger.warning(f"Could not get template details: {e}, using default role 'Signer'")
            role_name = 'Signer'
        
        payload = {
            "template_id": template_id,
            "subject": subject,
            "message": message,
            "test_mode": test_mode,  # Use configured test mode setting
            "signers": [
                {
                    "email_address": signer_email,
                    "name": signer_name,
                    "role": role_name
                }
            ]
        }
        
        if custom_fields:
            payload["custom_fields"] = [
                {"name": key, "value": value} 
                for key, value in custom_fields.items()
            ]
        
        try:
            # Convert to form data format as required by Dropbox Sign API
            # Using role-based string indices as required by the API
            form_data = {
                "template_id": payload["template_id"],
                "subject": payload["subject"], 
                "message": payload["message"],
                "test_mode": "1" if payload["test_mode"] else "0"
            }
            
            # For template-based requests, we need to use the actual role name
            signer = payload["signers"][0]
            role_name = signer.get("role", "Signer")
            form_data[f"signers[{role_name}][email_address]"] = signer["email_address"]
            form_data[f"signers[{role_name}][name]"] = signer["name"]
            
            # Add custom fields if present
            if custom_fields:
                for i, (key, value) in enumerate(custom_fields.items()):
                    form_data[f"custom_fields[{i}][name]"] = key
                    form_data[f"custom_fields[{i}][value]"] = value
            
            # Remove Content-Type header to let requests set it automatically for form data
            headers_copy = self.headers.copy()
            headers_copy.pop('Content-Type', None)
            
            logger.info(f"Sending signature request with form data: {form_data}")
            response = requests.post(url, data=form_data, headers=headers_copy, auth=self.auth)
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Signature request sent successfully: {result.get('signature_request', {}).get('signature_request_id')}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to send signature request: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_details = e.response.json()
                    logger.error(f"Dropbox Sign API error details: {error_details}")
                except:
                    logger.error(f"Raw response: {e.response.text}")
            raise
    
    def get_signature_request(self, signature_request_id: str) -> Dict[str, Any]:
        """Get signature request details"""
        
        url = f"{self.base_url}/signature_request/{signature_request_id}"
        
        try:
            response = requests.get(url, headers=self.headers, auth=self.auth)
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get signature request: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_details = e.response.json()
                    logger.error(f"Dropbox Sign API error details: {error_details}")
                except:
                    logger.error(f"Raw response: {e.response.text}")
            raise
    
    def create_embedded_with_template(
        self,
        template_id: str,
        client_id: str,
        signer_email: str,
        signer_name: str,
        subject: str = "Please sign this document",
        message: str = "Please review and sign this consent form.",
        custom_fields: Optional[Dict[str, str]] = None,
        test_mode: Optional[bool] = None
    ) -> Dict[str, Any]:
        """
        Create embedded signature request using template.
        
        Args:
            template_id: Dropbox Sign template ID
            client_id: API app client ID (required for embedded signing)
            signer_email: Email address of the signer
            signer_name: Full name of the signer
            subject: Email subject line
            message: Message to the signer
            custom_fields: Optional custom fields for template
            test_mode: Whether to use test mode
            
        Returns:
            Dict containing signature request data with signature_id for embedded URL generation
        """
        # Use configuration setting if test_mode not explicitly provided
        if test_mode is None:
            test_mode = get_settings().DROPBOX_SIGN_TEST_MODE
        
        logger.info(f"Creating embedded signature request with template {template_id}")
        logger.info(f"Signer: {signer_name} <{signer_email}>")
        logger.info(f"Test mode: {test_mode}")
        
        url = f"{self.base_url}/signature_request/create_embedded_with_template"
        
        # Get template details to find the correct signer role
        try:
            template_details = self.get_template(template_id)
            signer_roles = template_details.get('template', {}).get('signer_roles', [])
            if signer_roles:
                role_name = signer_roles[0].get('name', 'Signer')
                logger.info(f"Using template signer role: {role_name}")
            else:
                role_name = 'Signer'  # Default fallback
                logger.warning(f"No signer roles found in template {template_id}, using default 'Signer'")
        except Exception as e:
            logger.warning(f"Could not get template details: {e}, using default role 'Signer'")
            role_name = 'Signer'
        
        # Prepare form data for embedded signature request
        form_data = {
            "client_id": client_id,
            "template_id": template_id,
            "subject": subject,
            "message": message,
            "test_mode": "1" if test_mode else "0"
        }
        
        # Add signer information using role-based format
        form_data[f"signers[{role_name}][email_address]"] = signer_email
        form_data[f"signers[{role_name}][name]"] = signer_name
        
        # Add custom fields if present
        if custom_fields:
            for i, (key, value) in enumerate(custom_fields.items()):
                form_data[f"custom_fields[{i}][name]"] = key
                form_data[f"custom_fields[{i}][value]"] = value
        
        try:
            # Remove Content-Type header to let requests set it automatically for form data
            headers_copy = self.headers.copy()
            headers_copy.pop('Content-Type', None)
            
            logger.info(f"Sending embedded signature request with form data keys: {list(form_data.keys())}")
            response = requests.post(url, data=form_data, headers=headers_copy, auth=self.auth)
            response.raise_for_status()
            
            result = response.json()
            signature_request_id = result.get('signature_request', {}).get('signature_request_id')
            signatures = result.get('signature_request', {}).get('signatures', [])
            
            logger.info(f"Embedded signature request created successfully: {signature_request_id}")
            logger.info(f"Found {len(signatures)} signatures")
            
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to create embedded signature request: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_details = e.response.json()
                    logger.error(f"Dropbox Sign API error details: {error_details}")
                except:
                    logger.error(f"Raw response: {e.response.text}")
            raise
    
    def get_embedded_sign_url(self, signature_id: str) -> Dict[str, Any]:
        """
        Get embedded signing URL for a specific signature.
        
        Args:
            signature_id: The signature ID (not signature_request_id) from create_embedded_with_template
            
        Returns:
            Dict containing embedded signing URL and expiration time
        """
        logger.info(f"Getting embedded sign URL for signature ID: {signature_id}")
        
        url = f"{self.base_url}/embedded/sign_url/{signature_id}"
        
        try:
            response = requests.get(url, headers=self.headers, auth=self.auth)
            response.raise_for_status()
            
            result = response.json()
            embedded_data = result.get('embedded', {})
            sign_url = embedded_data.get('sign_url')
            expires_at = embedded_data.get('expires_at')
            
            logger.info(f"Generated embedded sign URL: {sign_url[:50]}...")
            logger.info(f"URL expires at: {expires_at}")
            
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get embedded sign URL: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_details = e.response.json()
                    logger.error(f"Dropbox Sign API error details: {error_details}")
                except:
                    logger.error(f"Raw response: {e.response.text}")
            raise
    
    def download_files(self, signature_request_id: str, file_type: str = "pdf") -> bytes:
        """Download signed document"""
        
        url = f"{self.base_url}/signature_request/files/{signature_request_id}"
        
        try:
            response = requests.get(
                url, 
                headers=self.headers,
                auth=self.auth,
                params={"file_type": file_type}
            )
            response.raise_for_status()
            return response.content
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to download files for {signature_request_id}: {str(e)}")
            raise
    
    def verify_webhook_signature(self, payload: str) -> bool:
        """
        Verify webhook signature using Dropbox Sign's event_hash verification.
        
        Based on Dropbox Sign documentation:
        https://developers.hellosign.com/docs/events/walkthrough/#event-hash-verification
        
        The HMAC is calculated using:
        - API key as the secret
        - event_time + event_type concatenated as the message
        - SHA256 hash function
        - The result is a hex string, compared against event_hash in the payload.
        
        Args:
            payload: JSON string payload from webhook.
            
        Returns:
            bool: True if signature is valid, False otherwise
        """
        import hmac
        import hashlib
        import json
        
        if not self.api_key:
            logger.error("DROPBOX_SIGN_API_KEY is required for webhook signature verification")
            return False
        
        try:
            # Parse the JSON payload to extract event data
            event_data = json.loads(payload)
            event = event_data.get('event', {})
            event_time = str(event.get('event_time')) # Ensure it is a string
            event_type = event.get('event_type')
            event_hash = event.get('event_hash')
            
            if not all([event_time, event_type, event_hash]):
                logger.error("Missing event_time, event_type, or event_hash in webhook payload for verification")
                return False
            
            # Create the message by concatenating event_time + event_type
            message = f"{event_time}{event_type}"
            
            # Generate HMAC using API key as secret
            expected_hash = hmac.new(
                self.api_key.encode('utf-8'),
                message.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            # Compare hashes using constant-time comparison
            is_valid = hmac.compare_digest(event_hash, expected_hash)
            
            if is_valid:
                logger.info(f" Webhook event_hash verified successfully for event: {event_type}")
            else:
                logger.warning(
                    f" Webhook event_hash verification failed for event: {event_type}. "
                    f"Expected: {expected_hash}, Got: {event_hash}"
                )
            
            return is_valid
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse webhook payload for signature verification: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Error during webhook signature verification: {str(e)}")
            return False 