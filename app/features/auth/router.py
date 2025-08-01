from fastapi import APIRouter, status, Request, Depends, BackgroundTasks, Response, Query
from fastapi.security import OAuth2PasswordRequestForm
from .service import (
    create_user_service,
    login_service,
    login_service_with_user_model,
    create_password_reset_token_service,
    verify_password_reset_service,
    reset_password_service,
    refresh_access_token,
)
from .schema import (
    UserCreate,
    LoginRequest,
    UserResponse,
    TokenResponse,
    ResetPasswordVerify,
    CookieTokenResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    LogoutResponse,
)
from app.utils.dependencies import CurrentUser, OptionalCurrentUser, DbSession
from app.utils.rate_limiter import limiter
from app.services.email import send_password_reset_email
from app.utils.security import (
    set_auth_cookies,
    delete_auth_cookies,
    get_token_from_cookies,
)
from fastapi import HTTPException
from app.utils.config import settings
from app.utils.audit import AuditLogger, AuditEventType, AuditOutcome
import os
from .service import setup_2fa, verify_2fa, verify_email_service

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.get("/verify-email", status_code=status.HTTP_200_OK)
@limiter.limit("10/minute")
async def verify_email(
    db: DbSession,
    request: Request,
    token: str = Query(..., description="Email verification token")
):
    message = verify_email_service(db, token)
    return {"message": message}


@router.post("/token", response_model=TokenResponse, status_code=status.HTTP_200_OK)
@limiter.limit("10/minute")
async def login(
    db: DbSession, 
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends()
):
    login_request = LoginRequest(
        email=form_data.username,
        password=form_data.password
    )
    
    try:
        result = login_service_with_user_model(db, login_request)
        
        # Log successful login using user model from service response (no additional query needed)
        if result.user_model:
            AuditLogger.log_authentication_event(
                db=db,
                event_type=AuditEventType.LOGIN,
                user=result.user_model,
                request=request,
                outcome=AuditOutcome.SUCCESS,
                additional_data={"login_method": "oauth2_token"}
            )
        
        # Return TokenResponse format to maintain API compatibility
        return TokenResponse(
            access_token=result.access_token,
            refresh_token=result.refresh_token,
            token_type=result.token_type
        )
        
    except HTTPException as e:
        # Log failed login attempt
        AuditLogger.log_authentication_event(
            db=db,
            event_type=AuditEventType.LOGIN_FAILED,
            user_email=form_data.username,
            request=request,
            outcome=AuditOutcome.FAILURE,
            error_message=str(e.detail),
            additional_data={"login_method": "oauth2_token"}
        )
        raise


@router.post("/token-json", response_model=TokenResponse, status_code=status.HTTP_200_OK)
@limiter.limit("10/minute")
async def login_with_json_body(
    db: DbSession,
    request: Request,
    form_data: LoginRequest = Depends()
):
    return login_service(db, form_data)


@router.post("/token-query", response_model=TokenResponse, status_code=status.HTTP_200_OK)
@limiter.limit("10/minute")
async def login_with_query_params(
    db: DbSession,
    request: Request,
    email: str = Query(..., description="User email address"),
    password: str = Query(..., description="User password"),
    twofa_token: str = Query(None, description="Two-factor authentication token (optional)")
):
    login_request = LoginRequest(
        email=email,
        password=password,
        twofa_token=twofa_token
    )
    return login_service(db, login_request)


@router.post(
    "/login", response_model=CookieTokenResponse, status_code=status.HTTP_200_OK
)
@limiter.limit("10/minute")
async def login_with_cookies(
    db: DbSession,
    request: Request,
    response: Response,
    form_data: LoginRequest = Depends(),
):
    try:
        result = login_service_with_user_model(db, form_data)
        set_auth_cookies(response, result.access_token, result.refresh_token)
        
        # Log successful login using user model from service response (no additional query needed)
        if result.user_model:
            AuditLogger.log_authentication_event(
                db=db,
                event_type=AuditEventType.LOGIN,
                user=result.user_model,
                request=request,
                outcome=AuditOutcome.SUCCESS,
                additional_data={"login_method": "cookie_based"}
            )
        
        return CookieTokenResponse(message="Login successful")
        
    except HTTPException as e:
        # Log failed login attempt
        AuditLogger.log_authentication_event(
            db=db,
            event_type=AuditEventType.LOGIN_FAILED,
            user_email=form_data.email,
            request=request,
            outcome=AuditOutcome.FAILURE,
            error_message=str(e.detail),
            additional_data={"login_method": "cookie_based"}
        )
        raise

@router.post("/refresh", response_model=RefreshTokenResponse)
@limiter.limit("10/minute")
async def refresh_token(
    db: DbSession,
    request: Request,
    response: Response,
    refresh_data: RefreshTokenRequest = None,
):
    refresh_token = None
    if refresh_data and refresh_data.refresh_token:
        refresh_token = refresh_data.refresh_token
    else:
        refresh_token = get_token_from_cookies(request, "refresh_token")

    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is required",
        )

    new_access_token = refresh_access_token(db, refresh_token)
    if get_token_from_cookies(request, "refresh_token"):
        set_auth_cookies(response, new_access_token, refresh_token)

    return RefreshTokenResponse(access_token=new_access_token)


@router.post("/logout", response_model=LogoutResponse)
async def logout(db: DbSession, request: Request, response: Response, current_user: OptionalCurrentUser):
   
    # Always clear authentication cookies regardless of authentication status
    delete_auth_cookies(response)
    
    # Log logout event only if user is authenticated
    if current_user:
        AuditLogger.log_authentication_event(
            db=db,
            event_type=AuditEventType.LOGOUT,
            user=current_user,
            request=request,
            outcome=AuditOutcome.SUCCESS,
            additional_data={"logout_method": "manual"}
        )
    
    return LogoutResponse()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def register(request: Request, user: UserCreate, db: DbSession, background_tasks: BackgroundTasks):
    db_user = await create_user_service(db=db, user_input=user, background_tasks=background_tasks)
    if settings.USER_VERIFICATION_CHECK:
        if not db_user.user_data:
            db_user.user_data = {}
        db_user.user_data["message"] = "Verification email sent. Please check your inbox to verify your account."
    
    return db_user

@router.get("/verification-status", status_code=status.HTTP_200_OK)
async def verification_status(current_user: CurrentUser):
    return {
        "is_verified": current_user.is_user_confirmed,
        "verification_required": settings.USER_VERIFICATION_CHECK
    }

@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_current_user(current_user: CurrentUser):
    return current_user


@router.get("/test/reset-password-email", status_code=status.HTTP_200_OK)
async def test_password_reset_email(background_tasks: BackgroundTasks):
    email = "mtalha@texagon.io"
    first_name = "Talha"
    frontend_url = os.environ.get("FRONTEND_URL", "http://localhost:3000")
    reset_link = f"{frontend_url}/auth/reset-password?token=test-token-12345"
    
    await send_password_reset_email(
        background_tasks,
        user_email=email,
        first_name=first_name,
        reset_link=reset_link,
    )
    
    return {
        "message": f"Test password reset email sent to {email}",
        "reset_link": reset_link,
    }


@router.post("/reset-password/request", status_code=status.HTTP_200_OK)
async def create_password_reset_token(
    db: DbSession,
    request: Request,
    email: str,
    background_tasks: BackgroundTasks
):
    user, token = await create_password_reset_token_service(db, email)

    if token:
        frontend_url = os.environ.get("FRONTEND_URL", "http://localhost:3000")
        reset_link = f"{frontend_url}/auth/reset-password?token={token}"
        first_name = user.first_name if user else ""

        await send_password_reset_email(
            background_tasks,
            user_email=email,
            first_name=first_name,
            reset_link=reset_link,
        )

    return {
        "message": "If an account with that email exists, a password reset link has been sent to your email."
    }


@router.post("/reset-password")
async def reset_password(db: DbSession, request: Request, data: ResetPasswordVerify):
    user = await verify_password_reset_service(db, data.token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired token",
        )
    success = await reset_password_service(db, data.token, data.new_password)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reset password",
        )
    return {"message": "Password reset successfully"}

@router.post("/2fa/setup", status_code=status.HTTP_200_OK)
async def setup_twofa(
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
):
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User not authenticated"
        )
    
    secret, qr_code = await setup_2fa(db, current_user)
    
    return {
        "message": "2FA setup successful",
        "secret": secret,
        "qr_code": qr_code
    }

@router.post("/2fa/verify", status_code=status.HTTP_200_OK)
async def verify_twofa(
    db: DbSession,
    request: Request,
    current_user: CurrentUser,
    token: str
):
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User not authenticated"
        )
    
    is_valid = await verify_2fa(db, current_user, token)
    
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid 2FA token"
        )
    
    return {"message": "2FA verification successful"}
