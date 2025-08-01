from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError
from sqlalchemy import desc, func
from typing import List, Optional
import uuid

from app.models.form import Form, FormVersion, Question, FormQuestion
from app.features.forms.schema import (
    FormCreate, FormUpdate, FormVersionCreate, FormVersionUpdate,
    QuestionCreate, QuestionUpdate, FormQuestionCreate
)

class FormService:
    
    @staticmethod
    def create_form(db: Session, form_data: FormCreate) -> Form:
        db_form = Form(**form_data.model_dump())
        db.add(db_form)
        db.commit()
        db.refresh(db_form)
        return db_form
    
    @staticmethod
    def get_forms(db: Session, skip: int = 0, limit: int = 100) -> List[Form]:
        return db.query(Form).offset(skip).limit(limit).all()
    
    @staticmethod
    def get_forms_with_counts(db: Session, skip: int = 0, limit: int = 100) -> List[dict]:
        active_count_subquery = (
            db.query(
                FormVersion.form_id,
                func.count(FormVersion.id).label('active_count')
            )
            .filter(FormVersion.status == 'active')
            .group_by(FormVersion.form_id)
            .subquery()
        )
        
        total_count_subquery = (
            db.query(
                FormVersion.form_id,
                func.count(FormVersion.id).label('total_count')
            )
            .group_by(FormVersion.form_id)
            .subquery()
        )
        
        query = (
            db.query(
                Form.id,
                Form.name,
                Form.description,
                Form.created_at,
                Form.updated_at,
                func.coalesce(active_count_subquery.c.active_count, 0).label('active_version_count'),
                func.coalesce(total_count_subquery.c.total_count, 0).label('total_versions')
            )
            .outerjoin(
                active_count_subquery,
                Form.id == active_count_subquery.c.form_id
            )
            .outerjoin(
                total_count_subquery,
                Form.id == total_count_subquery.c.form_id
            )
            .offset(skip)
            .limit(limit)
        )
        
        results = query.all()
        return [
            {
                'id': row.id,
                'name': row.name,
                'description': row.description,
                'created_at': row.created_at,
                'updated_at': row.updated_at,
                'active_version_count': row.active_version_count,
                'total_versions': row.total_versions
            }
            for row in results
        ]
    
    @staticmethod
    def get_form(db: Session, form_id: uuid.UUID) -> Optional[Form]:
        return db.query(Form).options(
            joinedload(Form.versions).joinedload(FormVersion.form_questions).joinedload(FormQuestion.question)
        ).filter(Form.id == form_id).first()
    
    @staticmethod
    def update_form(db: Session, form_id: uuid.UUID, form_data: FormUpdate) -> Optional[Form]:
        db_form = db.query(Form).filter(Form.id == form_id).first()
        if not db_form:
            return None
        
        update_data = form_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_form, field, value)
        
        db.commit()
        db.refresh(db_form)
        return db_form
    
    @staticmethod
    def delete_form(db: Session, form_id: uuid.UUID) -> bool:
        db_form = db.query(Form).filter(Form.id == form_id).first()
        if not db_form:
            return False
        
        db.delete(db_form)
        db.commit()
        return True

class FormVersionService:
    
    @staticmethod
    def _normalize_display_orders(questions: List) -> List:
        if not questions:
            return questions
        
        used_orders = set()
        normalized_questions = []
        
        for i, question_data in enumerate(questions):
            if not hasattr(question_data, 'display_order') or question_data.display_order is None:
                question_data.display_order = i + 1
            normalized_questions.append(question_data)
        
        normalized_questions.sort(key=lambda x: x.display_order)
        
        final_questions = []
        for question_data in normalized_questions:
            intended_order = question_data.display_order
            
            while intended_order in used_orders:
                intended_order += 1
            
            question_data.display_order = intended_order
            used_orders.add(intended_order)
            final_questions.append(question_data)
        
        return final_questions
    
    @staticmethod
    def create_version(db: Session, form_id: uuid.UUID, version_data: FormVersionCreate) -> FormVersion:
        existing_versions = db.query(FormVersion).filter(
            FormVersion.form_id == form_id
        ).with_for_update().all()
        
        next_version = max([v.version_number for v in existing_versions], default=0) + 1
        
        db_version = FormVersion(
            form_id=form_id,
            version_number=next_version,
            status=version_data.status
        )
        db.add(db_version)
        db.flush()
        
        normalized_questions = FormVersionService._normalize_display_orders(version_data.questions)
        
        for question_data in normalized_questions:
            db_form_question = FormQuestion(
                form_version_id=db_version.id,
                question_id=question_data.question_id,
                display_order=question_data.display_order,
                is_required=question_data.is_required,
                conditional_logic=question_data.conditional_logic
            )
            db.add(db_form_question)
        
        db.commit()
        db.refresh(db_version)
        return db_version
    
    @staticmethod
    def get_versions(db: Session, form_id: uuid.UUID) -> List[FormVersion]:
        return db.query(FormVersion).options(
            joinedload(FormVersion.form_questions).joinedload(FormQuestion.question)
        ).filter(FormVersion.form_id == form_id).order_by(desc(FormVersion.version_number)).all()
    
    @staticmethod
    def get_version(db: Session, version_id: uuid.UUID) -> Optional[FormVersion]:
        return db.query(FormVersion).options(
            joinedload(FormVersion.form_questions).joinedload(FormQuestion.question)
        ).filter(FormVersion.id == version_id).first()
    
    @staticmethod
    def get_active_version(db: Session, form_id: uuid.UUID) -> Optional[FormVersion]:
        return db.query(FormVersion).options(
            joinedload(FormVersion.form_questions).joinedload(FormQuestion.question)
        ).filter(
            FormVersion.form_id == form_id,
            FormVersion.status == "active"
        ).first()
    
    @staticmethod
    def update_version(db: Session, version_id: uuid.UUID, version_data: FormVersionUpdate) -> Optional[FormVersion]:
        db_version = db.query(FormVersion).filter(FormVersion.id == version_id).first()
        if not db_version:
            return None
        
        if version_data.status and version_data.status == "active":
            db.query(FormVersion).filter(
                FormVersion.form_id == db_version.form_id,
                FormVersion.status == "active"
            ).update({"status": "archived"})
        
        update_data = version_data.model_dump(exclude_unset=True, exclude={"questions"})
        for field, value in update_data.items():
            setattr(db_version, field, value)
        
        if version_data.questions is not None:
            db.query(FormQuestion).filter(FormQuestion.form_version_id == version_id).delete()
            
            # Normalize display orders to ensure uniqueness
            normalized_questions = FormVersionService._normalize_display_orders(version_data.questions)
            
            for question_data in normalized_questions:
                db_form_question = FormQuestion(
                    form_version_id=version_id,
                    question_id=question_data.question_id,
                    display_order=question_data.display_order,
                    is_required=question_data.is_required,
                    conditional_logic=question_data.conditional_logic
                )
                db.add(db_form_question)
        
        db.commit()
        db.refresh(db_version)
        return db_version

class QuestionService:
    
    @staticmethod
    def create_question(db: Session, question_data: QuestionCreate) -> Question:
        db_question = Question(**question_data.model_dump())
        db.add(db_question)
        db.commit()
        db.refresh(db_question)
        return db_question
    
    @staticmethod
    def get_questions(db: Session, skip: int = 0, limit: int = 100) -> List[Question]:
        return db.query(Question).offset(skip).limit(limit).all()
    
    @staticmethod
    def get_question(db: Session, question_id: uuid.UUID) -> Optional[Question]:
        return db.query(Question).filter(Question.id == question_id).first()
    
    @staticmethod
    def update_question(db: Session, question_id: uuid.UUID, question_data: QuestionUpdate) -> Optional[Question]:
        db_question = db.query(Question).filter(Question.id == question_id).first()
        if not db_question:
            return None
        
        update_data = question_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_question, field, value)
        
        db.commit()
        db.refresh(db_question)
        return db_question
    
    @staticmethod
    def delete_question(db: Session, question_id: uuid.UUID) -> bool:
        db_question = db.query(Question).filter(Question.id == question_id).first()
        if not db_question:
            return False
        
        try:
            db.delete(db_question)
            db.commit()
            return True
        except IntegrityError:
            db.rollback()
            return False

    @staticmethod
    def get_question_by_text(db: Session, question_text: str) -> Optional[Question]:
        """Get question by text content (for intake mapping)"""
        return db.query(Question).filter(Question.text == question_text).first() 