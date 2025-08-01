from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, func, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import uuid
from app.utils.database import Base

class Form(Base):
    __tablename__ = 'forms'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    versions = relationship("FormVersion", back_populates="form", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Form(name='{self.name}')>"

class FormVersion(Base):
    __tablename__ = 'form_versions'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    form_id = Column(UUID(as_uuid=True), ForeignKey('forms.id'), nullable=False)
    version_number = Column(Integer, nullable=False)
    form_version = Column(String, nullable=True)
    status = Column(String, default='draft', nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    form = relationship("Form", back_populates="versions")
    form_questions = relationship("FormQuestion", back_populates="form_version", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<FormVersion(form_id='{self.form_id}', version={self.version_number}, form_version='{self.form_version}', status='{self.status}')>"

class Question(Base):
    __tablename__ = 'questions'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_type = Column(String, nullable=False)
    text = Column(Text, nullable=False)
    options = Column(JSONB, nullable=True)
    hints = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    form_questions = relationship("FormQuestion", back_populates="question")

    def __repr__(self):
        return f"<Question(type='{self.question_type}', text='{self.text[:50]}...')>"

class FormQuestion(Base):
    __tablename__ = 'form_questions'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    form_version_id = Column(UUID(as_uuid=True), ForeignKey('form_versions.id'), nullable=False)
    question_id = Column(UUID(as_uuid=True), ForeignKey('questions.id'), nullable=False)
    display_order = Column(Integer, nullable=False)
    is_required = Column(Boolean, default=True, nullable=False)
    conditional_logic = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    form_version = relationship("FormVersion", back_populates="form_questions")
    question = relationship("Question", back_populates="form_questions")

    def __repr__(self):
        return f"<FormQuestion(form_version_id='{self.form_version_id}', question_id='{self.question_id}', order={self.display_order})>" 