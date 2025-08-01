#!/usr/bin/env python3
"""
Script to populate the default consent template in the database.
Run this after setting up Dropbox Sign and creating a template.

This script creates a consent template that works with the consent-first workflow,
where only email is required for Dropbox Sign integration.

Usage:
    python scripts/populate_consent_template.py --template-id YOUR_DROPBOX_TEMPLATE_ID
"""

import os
import sys
import argparse
import uuid
from datetime import datetime

# Add the project root to the Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from sqlalchemy.orm import Session
from app.utils.database import get_db
from app.models.consent import ConsentTemplate

def create_default_template(template_id: str) -> None:
    """Create the default consent template"""
    
    db: Session = next(get_db())
    
    try:
        # Check if template already exists
        existing = db.query(ConsentTemplate).filter(
            ConsentTemplate.dropbox_template_id == template_id
        ).first()
        
        if existing:
            print(f"Template with ID {template_id} already exists. Updating...")
            existing.is_active = True
            existing.merge_fields = {
                "signer_email": "Signer's email address for consent workflow",
                "submission_date": "Date of consent form submission"
            }
            db.commit()
            print(f"Updated existing template: {existing.name}")
            print(f"Updated merge fields: {list(existing.merge_fields.keys())}")
            return
        
        # Create new template for consent-first workflow
        template = ConsentTemplate(
            name="Sylva Health Consent Form",
            dropbox_template_id=template_id,
            merge_fields={
                "signer_email": "Signer's email address for consent workflow",
                "submission_date": "Date of consent form submission"
            },
            is_active=True
        )
        
        db.add(template)
        db.commit()
        
        print(f"Successfully created consent template:")
        print(f"  ID: {template.id}")
        print(f"  Name: {template.name}")
        print(f"  Dropbox Template ID: {template.dropbox_template_id}")
        print(f"  Merge Fields: {list(template.merge_fields.keys())}")
        print(f"")
        print(f"Template configured for consent-first workflow:")
        print(f"  - Only email required for Dropbox Sign")
        print(f"  - Patient data collected after consent signing")
        print(f"  - Simplified merge fields for better integration")
        
    except Exception as e:
        print(f"Error creating template: {e}")
        db.rollback()
        raise
    finally:
        db.close()

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Create default consent template")
    parser.add_argument(
        "--template-id", 
        required=True,
        help="Dropbox Sign template ID"
    )
    
    args = parser.parse_args()
    
    print(f"Creating consent template with Dropbox ID: {args.template_id}")
    create_default_template(args.template_id)
    print("Done!")

if __name__ == "__main__":
    main() 