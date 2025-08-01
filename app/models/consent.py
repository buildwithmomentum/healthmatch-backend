from sqlalchemy import Column, String, DateTime, Text, Boolean, func, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import uuid
from enum import Enum
from app.utils.database import Base

class ConsentStatus(str, Enum):
    """Enum for consent request status values."""
    PREPARING = "preparing"
    SENT = "sent"
    VIEWED = "viewed"
    SIGNED = "signed"
    COMPLETED = "completed"
    DECLINED = "declined"
    ERROR = "error"

class ConsentTemplate(Base):
    __tablename__ = 'consent_templates'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    dropbox_template_id = Column(String, unique=True, nullable=False)
    merge_fields = Column(JSONB, default={})
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    consent_requests = relationship("ConsentRequest", back_populates="template")

    def __repr__(self):
        return f"<ConsentTemplate(id='{self.id}', name='{self.name}')>"

class ConsentRequest(Base):
    __tablename__ = 'consent_requests'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey('patients.id'), nullable=True)
    template_id = Column(UUID(as_uuid=True), ForeignKey('consent_templates.id'), nullable=False)
    envelope_id = Column(String, unique=True)
    status = Column(String, default=ConsentStatus.PREPARING)
    sent_at = Column(DateTime(timezone=True))
    signed_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    dropbox_sign_url = Column(String)
    final_document_url = Column(String)
    error_message = Column(Text)
    request_metadata = Column(JSONB, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    patient = relationship("Patient")
    template = relationship("ConsentTemplate", back_populates="consent_requests")

    def __repr__(self):
        return f"<ConsentRequest(id='{self.id}', patient_id='{self.patient_id}', status='{self.status}')>" 