from sqlalchemy import Column, String, DateTime, func, ForeignKey, DECIMAL, Text, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import uuid
from app.utils.database import Base

class Match(Base):
    __tablename__ = 'matches'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id = Column(UUID(as_uuid=True), ForeignKey('patients.id'), nullable=False)
    trial_id = Column(UUID(as_uuid=True), ForeignKey('trials.id'), nullable=False)
    
    # Matching score and details
    match_score = Column(DECIMAL(5, 2), nullable=True)  # Overall match score (0.00-100.00)
    inclusion_score = Column(DECIMAL(5, 2), nullable=True)  # Inclusion criteria score
    exclusion_score = Column(DECIMAL(5, 2), nullable=True)  # Exclusion criteria score (0 = no exclusions matched)
    
    # Match status
    status = Column(String, default='pending', nullable=False)  # pending, approved, rejected, contacted
    
    # Matching details
    matching_details = Column(JSONB, default=lambda: {})  # Stores detailed rule evaluation results
    matched_rules_count = Column(Integer, default=0)  # Number of rules that matched
    total_rules_count = Column(Integer, default=0)  # Total number of rules evaluated
    
    # AI evaluation placeholder
    ai_evaluation = Column(JSONB, nullable=True)  # For future AI text evaluation results
    confidence_score = Column(DECIMAL(3, 2), nullable=True)  # AI confidence (0.00-1.00)
    
    # Metadata
    evaluated_at = Column(DateTime(timezone=True), nullable=True)  # When matching was performed
    reviewed_at = Column(DateTime(timezone=True), nullable=True)  # When match was manually reviewed
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=True)  # Who reviewed the match
    review_notes = Column(Text, nullable=True)  # Manual review notes
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    patient = relationship("Patient", foreign_keys=[patient_id])
    trial = relationship("Trial", foreign_keys=[trial_id])
    reviewer = relationship("User", foreign_keys=[reviewed_by])

    def __repr__(self):
        return f"<Match(patient_id='{self.patient_id}', trial_id='{self.trial_id}', score={self.match_score}, status='{self.status}')>" 