from fastapi import FastAPI, APIRouter
from app.features.auth.router import router as auth_router
from app.features.forms.router import router as forms_router
from app.features.intake.router import router as intake_router
from app.features.trials.router import router as trials_router
from app.features.admin.router import router as admin_router
from app.features.consent.router import router as consent_router
from app.features.matching.router import router as matching_router
from app.features.patient.router import router as patient_router

api_router = APIRouter(prefix="/api")

api_router.include_router(auth_router)
api_router.include_router(forms_router)
api_router.include_router(trials_router)
api_router.include_router(consent_router)

def register_intake_routes(app: FastAPI):
    app.include_router(intake_router)

def register_admin_routes(app: FastAPI):
    app.include_router(admin_router)

# Consent router is now included in api_router above
# def register_consent_routes(app: FastAPI):
#     app.include_router(consent_router)

def register_matching_routes(app: FastAPI):
    app.include_router(matching_router)

def register_patient_routes(app: FastAPI):
    app.include_router(patient_router)

def register_routes(app: FastAPI):
    app.include_router(api_router)
    register_intake_routes(app)
    register_admin_routes(app)
    register_patient_routes(app)
    # register_consent_routes(app)  # Now included in api_router
    register_matching_routes(app)