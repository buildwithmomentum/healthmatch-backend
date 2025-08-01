from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, func, ForeignKey, DECIMAL
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from app.utils.database import Base

class Trial(Base):
    __tablename__ = 'trials'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    sponsor_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=True)
    status = Column(String, default='active', nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    sponsor = relationship("User", foreign_keys=[sponsor_id])
    trial_rules = relationship("TrialRule", back_populates="trial", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Trial(name='{self.name}', status='{self.status}', sponsor_id='{self.sponsor_id}')>"

class TrialRule(Base):
    __tablename__ = 'trial_rules'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    trial_id = Column(UUID(as_uuid=True), ForeignKey('trials.id'), nullable=False)
    question_id = Column(UUID(as_uuid=True), ForeignKey('questions.id'), nullable=False)
    operator = Column(String, nullable=False)
    value = Column(Text, nullable=False)
    rule_type = Column(String, default='inclusion', nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    trial = relationship("Trial", back_populates="trial_rules")
    question = relationship("Question", foreign_keys=[question_id])

    def __repr__(self):
        return f"<TrialRule(trial_id='{self.trial_id}', question_id='{self.question_id}', operator='{self.operator}', rule_type='{self.rule_type}')>" 