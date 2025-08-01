from sqlalchemy import Column, String, DateTime, func, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB, INET
from sqlalchemy.orm import relationship
import uuid
from app.utils.database import Base

class AuditLog(Base):
    __tablename__ = 'audit_log'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=True)  # Nullable for system events
    event_type = Column(String, nullable=False)  # LOGIN, LOGOUT, CREATE, UPDATE, DELETE, ACCESS, etc.
    resource_type = Column(String, nullable=True)  # form, question, patient, trial, user, etc.
    resource_id = Column(UUID(as_uuid=True), nullable=True)  # ID of the affected resource
    action = Column(String, nullable=False)  # Detailed action description
    event_data = Column(JSONB, nullable=True)  # Additional context and details
    ip_address = Column(INET, nullable=True)  # Source IP address
    user_agent = Column(Text, nullable=True)  # Browser/client information
    request_id = Column(String, nullable=True)  # Request tracking ID
    session_id = Column(String, nullable=True)  # User session ID
    outcome = Column(String, nullable=False, default='SUCCESS')  # SUCCESS, FAILURE, ERROR
    error_message = Column(Text, nullable=True)  # Error details if outcome is not SUCCESS
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User", backref="audit_logs")

    def __repr__(self):
        return f"<AuditLog(id='{self.id}', user_id='{self.user_id}', event_type='{self.event_type}', action='{self.action}')>" 