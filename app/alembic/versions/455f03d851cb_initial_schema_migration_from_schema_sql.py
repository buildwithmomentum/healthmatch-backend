"""Initial schema migration from schema.sql

Revision ID: 455f03d851cb
Revises: 
Create Date: 2025-07-30 11:43:40.013027

"""
import os
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '455f03d851cb'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Run the initial schema.sql script."""
    # The path should be absolute from the WORKDIR in the Dockerfile, which is /app
    sql_file_path = '/app/migration/schema.sql'
    
    with open(sql_file_path) as f:
        op.execute(f.read())


def downgrade() -> None:
    """Drop all tables."""
    # List all tables in the order they should be dropped to respect foreign keys
    tables = [
        'audit_log',
        'patient_responses',
        'form_questions',
        'questions',
        'consent_requests',
        'consent_templates',
        'matches',
        'trial_rules',
        'trials',
        'form_versions',
        'forms',
        'patients',
        'users'
    ]
    
    for table in tables:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
        
    # Drop the userrole enum type if it exists
    op.execute("DROP TYPE IF EXISTS userrole")
