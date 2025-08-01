from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from typing import List
import uuid

from app.utils.database import DbSession
from app.utils.dependencies import AdminOrSponsorUser
from app.utils.audit import AuditLogger, AuditEventType, AuditOutcome
from app.models.user import User
from app.features.trials.service import TrialService, TrialRuleService
from app.features.trials.schema import (
    TrialCreate, TrialUpdate, TrialResponse, TrialSummaryResponse,
    TrialRuleCreateRequest, TrialRuleUpdate, TrialRuleResponse, TrialRuleListResponse,
    TrialRuleBulkCreateRequest, TrialRuleBulkCreateResponse
)

router = APIRouter(prefix="/trials", tags=["trials"])

# Trial Management Endpoints

@router.post("", response_model=TrialResponse, status_code=status.HTTP_201_CREATED)
def create_trial(
    db: DbSession,
    trial_data: TrialCreate,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """
    Create a new clinical trial.
    
    - **Sponsors**: Can only create trials for themselves (sponsor_id in request is ignored)
    - **Admins**: Can create trials for any sponsor or leave unassigned
    """
    try:
        trial = TrialService.create_trial(db, trial_data, current_user)
        
        # Log trial creation
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_CREATE,
            action="Trial created",
            user=current_user,
            resource_type="trial",
            resource_id=trial.id,
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "trial_name": trial.name,
                "trial_status": trial.status,
                "sponsor_id": str(trial.sponsor_id) if trial.sponsor_id else None,
                "user_role": current_user.role.value
            }
        )
        
        return trial
    except ValueError as e:
        # Log validation error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_CREATE,
            action="Failed trial creation - validation error",
            user=current_user,
            resource_type="trial",
            request=request,
            outcome=AuditOutcome.FAILURE,
            error_message=str(e),
            event_data={
                "trial_name": trial_data.name,
                "error_type": "validation",
                "user_role": current_user.role.value
            }
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("", response_model=List[TrialSummaryResponse])
def get_trials(
    db: DbSession,
    request: Request,
    current_user: AdminOrSponsorUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """
    Get list of trials with rule counts.
    
    - **Sponsors**: Only see their own trials
    - **Admins**: See all trials
    """
    try:
        trials_with_counts = TrialService.get_trials_with_counts(db, skip, limit, current_user)
        trial_list = [
            TrialSummaryResponse(
                id=trial_data['id'],
                name=trial_data['name'],
                description=trial_data['description'],
                sponsor_id=trial_data['sponsor_id'],
                status=trial_data['status'],
                rule_count=trial_data['rule_count'],
                created_at=trial_data['created_at'],
                updated_at=trial_data['updated_at']
            )
            for trial_data in trials_with_counts
        ]
        
        # Log trial list access
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_ACCESS,
            action="Trial list accessed",
            user=current_user,
            resource_type="trial",
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "trials_returned": len(trial_list),
                "user_role": current_user.role.value,
                "skip": skip,
                "limit": limit
            }
        )
        
        return trial_list
    except Exception as e:
        # Log system error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.SYSTEM_ERROR,
            action="Failed to retrieve trial list",
            user=current_user,
            resource_type="trial",
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e),
            event_data={
                "user_role": current_user.role.value,
                "skip": skip,
                "limit": limit
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error retrieving trials"
        )

@router.get("/{trial_id}", response_model=TrialResponse)
def get_trial(
    db: DbSession,
    trial_id: uuid.UUID,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """
    Get a specific trial by ID.
    
    - **Sponsors**: Can only access their own trials
    - **Admins**: Can access any trial
    """
    try:
        trial = TrialService.get_trial(db, trial_id, current_user)
        if not trial:
            # Log unauthorized access attempt
            AuditLogger.log_event(
                db=db,
                event_type=AuditEventType.TRIAL_ACCESS,
                action="Unauthorized trial access attempt",
                user=current_user,
                resource_type="trial",
                resource_id=trial_id,
                request=request,
                outcome=AuditOutcome.UNAUTHORIZED,
                event_data={
                    "user_role": current_user.role.value,
                    "error": "Trial not found or access denied"
                }
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail="Trial not found or access denied"
            )
        
        # Log successful trial access
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_ACCESS,
            action="Trial details accessed",
            user=current_user,
            resource_type="trial",
            resource_id=trial.id,
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "trial_name": trial.name,
                "trial_status": trial.status,
                "user_role": current_user.role.value,
                "rule_count": len(trial.trial_rules) if trial.trial_rules else 0
            }
        )
        
        return trial
    except HTTPException:
        raise
    except Exception as e:
        # Log system error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.SYSTEM_ERROR,
            action="Failed to retrieve trial details",
            user=current_user,
            resource_type="trial",
            resource_id=trial_id,
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e),
            event_data={
                "user_role": current_user.role.value
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error retrieving trial"
        )

@router.put("/{trial_id}", response_model=TrialResponse)
def update_trial(
    db: DbSession,
    trial_id: uuid.UUID,
    trial_data: TrialUpdate,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """
    Update a trial.
    
    - **Sponsors**: Can only update their own trials (cannot change sponsor_id)
    - **Admins**: Can update any trial and assign/reassign sponsors
    """
    try:
        trial = TrialService.update_trial(db, trial_id, trial_data, current_user)
        if not trial:
            # Log unauthorized access attempt
            AuditLogger.log_event(
                db=db,
                event_type=AuditEventType.TRIAL_UPDATE,
                action="Unauthorized trial update attempt",
                user=current_user,
                resource_type="trial",
                resource_id=trial_id,
                request=request,
                outcome=AuditOutcome.UNAUTHORIZED,
                event_data={
                    "user_role": current_user.role.value,
                    "error": "Trial not found or access denied"
                }
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail="Trial not found or access denied"
            )
        
        # Log successful trial update
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_UPDATE,
            action="Trial updated",
            user=current_user,
            resource_type="trial",
            resource_id=trial.id,
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "trial_name": trial.name,
                "trial_status": trial.status,
                "user_role": current_user.role.value,
                "updated_fields": {
                    key: getattr(trial_data, key) 
                    for key in trial_data.model_dump(exclude_unset=True).keys()
                }
            }
        )
        
        return trial
    except ValueError as e:
        # Log validation error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_UPDATE,
            action="Failed trial update - validation error",
            user=current_user,
            resource_type="trial",
            resource_id=trial_id,
            request=request,
            outcome=AuditOutcome.FAILURE,
            error_message=str(e),
            event_data={
                "user_role": current_user.role.value,
                "error_type": "validation"
            }
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        # Log system error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.SYSTEM_ERROR,
            action="Failed trial update - system error",
            user=current_user,
            resource_type="trial",
            resource_id=trial_id,
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e),
            event_data={
                "user_role": current_user.role.value
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error updating trial"
        )

@router.delete("/{trial_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trial(
    db: DbSession,
    trial_id: uuid.UUID,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """
    Delete a trial.
    
    - **Sponsors**: Can only delete their own trials
    - **Admins**: Can delete any trial
    """
    try:
        # Get trial details before deletion for audit logging
        trial = TrialService.get_trial(db, trial_id, current_user)
        trial_name = trial.name if trial else None
        
        # Use optimized delete method with already-fetched trial object
        if not TrialService.delete_trial_by_object(db, trial):
            # Log unauthorized access attempt
            AuditLogger.log_event(
                db=db,
                event_type=AuditEventType.TRIAL_DELETE,
                action="Unauthorized trial deletion attempt",
                user=current_user,
                resource_type="trial",
                resource_id=trial_id,
                request=request,
                outcome=AuditOutcome.UNAUTHORIZED,
                event_data={
                    "user_role": current_user.role.value,
                    "error": "Trial not found or access denied"
                }
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail="Trial not found or access denied"
            )
        
        # Log successful trial deletion
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_DELETE,
            action="Trial deleted",
            user=current_user,
            resource_type="trial",
            resource_id=trial_id,
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "trial_name": trial_name,
                "user_role": current_user.role.value
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        # Log system error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.SYSTEM_ERROR,
            action="Failed trial deletion - system error",
            user=current_user,
            resource_type="trial",
            resource_id=trial_id,
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e),
            event_data={
                "user_role": current_user.role.value
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error deleting trial"
        )

# Trial Rule Management Endpoints

@router.post("/{trial_id}/rules", response_model=TrialRuleResponse, status_code=status.HTTP_201_CREATED)
def create_trial_rule(
    db: DbSession,
    trial_id: uuid.UUID,
    rule_data: TrialRuleCreateRequest,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """
    Create a new rule for a trial.
    
    Access is based on trial ownership:
    - **Sponsors**: Can only create rules for their own trials
    - **Admins**: Can create rules for any trial
    """
    # Check trial access
    if not TrialService.can_access_trial(db, trial_id, current_user):
        # Log unauthorized access attempt
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_CREATE,
            action="Unauthorized trial rule creation attempt",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.UNAUTHORIZED,
            event_data={
                "trial_id": str(trial_id),
                "user_role": current_user.role.value,
                "error": "Trial not found or access denied"
            }
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Trial not found or access denied"
        )
    
    try:
        rule = TrialRuleService.create_rule(db, trial_id, rule_data)
        
        # Log successful rule creation
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_CREATE,
            action="Trial rule created",
            user=current_user,
            resource_type="trial_rule",
            resource_id=rule.id,
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "trial_id": str(trial_id),
                "rule_type": rule.rule_type,
                "operator": rule.operator,
                "question_id": str(rule.question_id),
                "user_role": current_user.role.value
            }
        )
        
        return rule
    except ValueError as e:
        # Log validation error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_CREATE,
            action="Failed trial rule creation - validation error",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.FAILURE,
            error_message=str(e),
            event_data={
                "trial_id": str(trial_id),
                "rule_type": rule_data.rule_type,
                "operator": rule_data.operator,
                "question_id": str(rule_data.question_id),
                "user_role": current_user.role.value,
                "error_type": "validation"
            }
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/{trial_id}/rules/bulk", response_model=TrialRuleBulkCreateResponse, status_code=status.HTTP_201_CREATED)
def create_trial_rules_bulk(
    db: DbSession,
    trial_id: uuid.UUID,
    rules_data: TrialRuleBulkCreateRequest,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """
    Create multiple rules for a trial in a single transaction.
    
    This endpoint allows creating up to 50 rules at once, making it easier for 
    frontends to set up complex trial criteria without multiple API calls.
    
    Access is based on trial ownership:
    - **Sponsors**: Can only create rules for their own trials
    - **Admins**: Can create rules for any trial
    
    All rules are validated before creation. If any rule fails validation,
    none of the rules will be created (atomic operation).
    """
    # Check trial access
    if not TrialService.can_access_trial(db, trial_id, current_user):
        # Log unauthorized access attempt
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_BULK_CREATE,
            action="Unauthorized bulk trial rule creation attempt",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.UNAUTHORIZED,
            event_data={
                "trial_id": str(trial_id),
                "user_role": current_user.role.value,
                "rule_count": len(rules_data.rules),
                "error": "Trial not found or access denied"
            }
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Trial not found or access denied"
        )
    
    try:
        created_rules = TrialRuleService.create_bulk_rules(db, trial_id, rules_data.rules)
        
        # Log successful bulk rule creation
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_BULK_CREATE,
            action="Trial rules created in bulk",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "trial_id": str(trial_id),
                "rules_created": len(created_rules),
                "rules_requested": len(rules_data.rules),
                "user_role": current_user.role.value,
                "rule_types": [rule.rule_type for rule in created_rules]
            }
        )
        
        return TrialRuleBulkCreateResponse(
            created_rules=created_rules,
            success_count=len(created_rules),
            total_count=len(rules_data.rules)
        )
    except ValueError as e:
        # Log validation error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_BULK_CREATE,
            action="Failed bulk trial rule creation - validation error",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.FAILURE,
            error_message=str(e),
            event_data={
                "trial_id": str(trial_id),
                "rules_requested": len(rules_data.rules),
                "user_role": current_user.role.value,
                "error_type": "validation"
            }
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/{trial_id}/rules", response_model=List[TrialRuleListResponse])
def get_trial_rules(
    db: DbSession,
    trial_id: uuid.UUID,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """
    Get all rules for a trial with question details.
    
    Access is based on trial ownership:
    - **Sponsors**: Can only view rules for their own trials
    - **Admins**: Can view rules for any trial
    """
    # Check trial access
    if not TrialService.can_access_trial(db, trial_id, current_user):
        # Log unauthorized access attempt
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_ACCESS,
            action="Unauthorized trial rule access attempt",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.UNAUTHORIZED,
            event_data={
                "trial_id": str(trial_id),
                "user_role": current_user.role.value,
                "error": "Trial not found or access denied"
            }
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Trial not found or access denied"
        )
    
    try:
        rules = TrialRuleService.get_rules(db, trial_id)
        rule_list = [TrialRuleListResponse(**rule) for rule in rules]
        
        # Log successful rule list access
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_ACCESS,
            action="Trial rule list accessed",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.SUCCESS,
            event_data={
                "trial_id": str(trial_id),
                "rules_returned": len(rule_list),
                "user_role": current_user.role.value
            }
        )
        
        return rule_list
    except Exception as e:
        # Log system error
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.SYSTEM_ERROR,
            action="Failed to retrieve trial rule list",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.ERROR,
            error_message=str(e),
            event_data={
                "trial_id": str(trial_id),
                "user_role": current_user.role.value
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error retrieving trial rules"
        )

@router.get("/rules/{rule_id}", response_model=TrialRuleResponse)
def get_trial_rule(
    db: DbSession,
    rule_id: uuid.UUID,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """
    Get a specific trial rule by ID.
    
    Access is based on the rule's trial ownership.
    """
    rule = TrialRuleService.get_rule(db, rule_id)
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    
    # Check trial access
    if not TrialService.can_access_trial(db, rule.trial_id, current_user):
        # Log unauthorized access attempt
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_ACCESS,
            action="Unauthorized trial rule access attempt",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.UNAUTHORIZED,
            event_data={
                "rule_id": str(rule_id),
                "trial_id": str(rule.trial_id),
                "user_role": current_user.role.value,
                "error": "Rule not found or access denied"
            }
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Rule not found or access denied"
        )
    
    # Log successful rule access
    AuditLogger.log_event(
        db=db,
        event_type=AuditEventType.TRIAL_RULE_ACCESS,
        action="Trial rule details accessed",
        user=current_user,
        resource_type="trial_rule",
        resource_id=rule.id,
        request=request,
        outcome=AuditOutcome.SUCCESS,
        event_data={
            "rule_id": str(rule_id),
            "trial_id": str(rule.trial_id),
            "rule_type": rule.rule_type,
            "operator": rule.operator,
            "question_id": str(rule.question_id),
            "user_role": current_user.role.value
        }
    )
    
    return rule

@router.put("/rules/{rule_id}", response_model=TrialRuleResponse)
def update_trial_rule(
    db: DbSession,
    rule_id: uuid.UUID,
    rule_data: TrialRuleUpdate,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """
    Update a trial rule.
    
    Access is based on the rule's trial ownership.
    """
    rule = TrialRuleService.get_rule(db, rule_id)
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    
    # Check trial access
    if not TrialService.can_access_trial(db, rule.trial_id, current_user):
        # Log unauthorized access attempt
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_UPDATE,
            action="Unauthorized trial rule update attempt",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.UNAUTHORIZED,
            event_data={
                "rule_id": str(rule_id),
                "trial_id": str(rule.trial_id),
                "user_role": current_user.role.value,
                "error": "Rule not found or access denied"
            }
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Rule not found or access denied"
        )
    
    updated_rule = TrialRuleService.update_rule(db, rule_id, rule_data)
    if not updated_rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    
    # Log successful rule update
    AuditLogger.log_event(
        db=db,
        event_type=AuditEventType.TRIAL_RULE_UPDATE,
        action="Trial rule updated",
        user=current_user,
        resource_type="trial_rule",
        resource_id=updated_rule.id,
        request=request,
        outcome=AuditOutcome.SUCCESS,
        event_data={
            "rule_id": str(rule_id),
            "trial_id": str(updated_rule.trial_id),
            "updated_fields": {
                key: getattr(rule_data, key) 
                for key in rule_data.model_dump(exclude_unset=True).keys()
            },
            "user_role": current_user.role.value
        }
    )
    
    return updated_rule

@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trial_rule(
    db: DbSession,
    rule_id: uuid.UUID,
    request: Request,
    current_user: AdminOrSponsorUser
):
    """
    Delete a trial rule.
    
    Access is based on the rule's trial ownership.
    """
    rule = TrialRuleService.get_rule(db, rule_id)
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    
    # Check trial access
    if not TrialService.can_access_trial(db, rule.trial_id, current_user):
        # Log unauthorized access attempt
        AuditLogger.log_event(
            db=db,
            event_type=AuditEventType.TRIAL_RULE_DELETE,
            action="Unauthorized trial rule deletion attempt",
            user=current_user,
            resource_type="trial_rule",
            request=request,
            outcome=AuditOutcome.UNAUTHORIZED,
            event_data={
                "rule_id": str(rule_id),
                "trial_id": str(rule.trial_id),
                "user_role": current_user.role.value,
                "error": "Rule not found or access denied"
            }
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Rule not found or access denied"
        )
    
    # Use optimized delete method with already-fetched rule object
    if not TrialRuleService.delete_rule_by_object(db, rule):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    
    # Log successful rule deletion
    AuditLogger.log_event(
        db=db,
        event_type=AuditEventType.TRIAL_RULE_DELETE,
        action="Trial rule deleted",
        user=current_user,
        resource_type="trial_rule",
        resource_id=rule_id,
        request=request,
        outcome=AuditOutcome.SUCCESS,
        event_data={
            "rule_id": str(rule_id),
            "trial_id": str(rule.trial_id),
            "user_role": current_user.role.value
        }
    )

# Utility Endpoints

@router.get("/meta/operators")
def get_available_operators():
    """Get list of available operators for trial rules"""
    return {"operators": TrialRuleService.get_available_operators()}

@router.get("/meta/rule-types")
def get_available_rule_types():
    """Get list of available rule types"""
    return {"rule_types": TrialRuleService.get_available_rule_types()} 