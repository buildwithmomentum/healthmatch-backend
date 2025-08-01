from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError, HTTPException
from pydantic import ValidationError
from typing import Dict, List

def format_validation_errors(errors) -> Dict[str, List[str]]:
    formatted_errors = {}
    
    for error in errors:
        field_name = error['loc'][-1]
        error_type = error['type']
        
        if error_type == 'missing':
            message = f"{field_name.replace('_', ' ')} field is required"
        elif error_type == 'string_too_short':
            min_length = error['ctx']['min_length']
            message = f"{field_name.replace('_', ' ')} must be at least {min_length} characters"
        elif error_type == 'value_error':
            message = str(error['msg'])
        else:
            message = error['msg']
        
        if field_name not in formatted_errors:
            formatted_errors[field_name] = []
        formatted_errors[field_name].append(message)
    
    return formatted_errors


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "message": "invalid data",
            "errors": format_validation_errors(exc.errors())
        }
    )

async def pydantic_validation_exception_handler(request: Request, exc: ValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "message": "invalid data", 
            "errors": format_validation_errors(exc.errors())
        }
    )

async def http_exception_handler(request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict) and "message" in exc.detail and "errors" in exc.detail:
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.detail
        )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={"message": str(exc.detail)}
    )

