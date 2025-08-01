from sqlalchemy import Column, String, DateTime, Text, func, ForeignKey, LargeBinary
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from app.utils.database import Base

class Patient(Base):
    __tablename__ = 'patients'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    encrypted_phi = Column(Text, nullable=False)
    email_hash = Column(String(64), nullable=False, index=True, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    responses = relationship("PatientResponse", back_populates="patient", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Patient(id='{self.id}')>"

class PatientResponse(Base):
    __tablename__ = 'patient_responses'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey('patients.id'), nullable=False)
    question_id = Column(UUID(as_uuid=True), ForeignKey('questions.id'), nullable=False)
    form_version_id = Column(UUID(as_uuid=True), ForeignKey('form_versions.id'), nullable=False)
    encrypted_answer = Column(LargeBinary, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    patient = relationship("Patient", back_populates="responses")
    question = relationship("Question")
    form_version = relationship("FormVersion")

    def __repr__(self):
        return f"<PatientResponse(patient_id='{self.patient_id}', question_id='{self.question_id}')>" 