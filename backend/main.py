from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import time

# Import TOON codec
from toon_codec import (
    json_to_toon, yaml_to_toon, toon_to_json, toon_to_yaml,
    json_to_yaml, yaml_to_json
)
import json
import yaml as yaml_lib


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Create the main app without a prefix
app = FastAPI()


# Health check for Cloud Run
@app.get("/")
async def health_check():
    return {"status": "ok"}


# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class ConvertRequest(BaseModel):
    input_text: str
    input_format: str  # TOON, JSON, YAML
    output_format: str  # TOON, JSON, YAML


class ConvertResponse(BaseModel):
    output_text: str
    meta: dict


class ValidateRequest(BaseModel):
    text: str
    format: str  # TOON, JSON, YAML


class ValidationError(BaseModel):
    line: int
    col: int
    message: str


class ValidateResponse(BaseModel):
    valid: bool
    errors: List[ValidationError]
    inferred_format: Optional[str] = None


# Conversion endpoint
@api_router.post("/convert", response_model=ConvertResponse)
async def convert(request: ConvertRequest):
    """Convert between TOON, JSON, and YAML formats"""
    try:
        start_time = time.time()
        input_text = request.input_text.strip()
        input_format = request.input_format.upper()
        output_format = request.output_format.upper()
        
        if not input_text:
            raise HTTPException(status_code=400, detail="Input text cannot be empty")
        
        # Perform conversion
        output_text = ""
        warnings = []
        
        if input_format == output_format:
            output_text = input_text
            warnings.append("Input and output formats are the same")
        elif input_format == "JSON" and output_format == "TOON":
            output_text = json_to_toon(input_text)
        elif input_format == "JSON" and output_format == "YAML":
            output_text = json_to_yaml(input_text)
        elif input_format == "YAML" and output_format == "TOON":
            output_text = yaml_to_toon(input_text)
        elif input_format == "YAML" and output_format == "JSON":
            output_text = yaml_to_json(input_text)
        elif input_format == "TOON" and output_format == "JSON":
            output_text = toon_to_json(input_text)
        elif input_format == "TOON" and output_format == "YAML":
            output_text = toon_to_yaml(input_text)
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported conversion: {input_format} to {output_format}"
            )
        
        duration_ms = int((time.time() - start_time) * 1000)
        
        return ConvertResponse(
            output_text=output_text,
            meta={
                "duration_ms": duration_ms,
                "size_in": len(input_text),
                "size_out": len(output_text),
                "warnings": warnings if warnings else None
            }
        )
    
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid JSON: {str(e)}"
        )
    except yaml_lib.YAMLError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid YAML: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Conversion error: {str(e)}"
        )


# Validation endpoint
@api_router.post("/validate", response_model=ValidateResponse)
async def validate(request: ValidateRequest):
    """Validate format and return detailed errors"""
    try:
        text = request.text.strip()
        format_type = request.format.upper()
        
        if not text:
            return ValidateResponse(
                valid=False,
                errors=[ValidationError(line=0, col=0, message="Input is empty")],
                inferred_format=None
            )
        
        errors = []
        
        if format_type == "JSON":
            try:
                json.loads(text)
                return ValidateResponse(valid=True, errors=[], inferred_format="JSON")
            except json.JSONDecodeError as e:
                errors.append(ValidationError(
                    line=e.lineno,
                    col=e.colno,
                    message=e.msg
                ))
                return ValidateResponse(valid=False, errors=errors, inferred_format=None)
        
        elif format_type == "YAML":
            try:
                yaml_lib.safe_load(text)
                return ValidateResponse(valid=True, errors=[], inferred_format="YAML")
            except yaml_lib.YAMLError as e:
                # Try to extract line/col from error
                line = getattr(e, 'problem_mark', None)
                if line:
                    errors.append(ValidationError(
                        line=line.line + 1,
                        col=line.column + 1,
                        message=str(e.problem)
                    ))
                else:
                    errors.append(ValidationError(
                        line=0,
                        col=0,
                        message=str(e)
                    ))
                return ValidateResponse(valid=False, errors=errors, inferred_format=None)
        
        elif format_type == "TOON":
            # Basic TOON validation (check if it can be decoded)
            try:
                from toon_codec import TOONDecoder
                decoder = TOONDecoder()
                decoder.decode(text)
                return ValidateResponse(valid=True, errors=[], inferred_format="TOON")
            except Exception as e:
                errors.append(ValidationError(
                    line=0,
                    col=0,
                    message=f"TOON parsing error: {str(e)}"
                ))
                return ValidateResponse(valid=False, errors=errors, inferred_format=None)
        
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported format: {format_type}"
            )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Validation error: {str(e)}"
        )


# Health check endpoint
@api_router.get("/")
async def root():
    return {"message": "TOON Converter API", "version": "1.0.0"}


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8080))  # Default to 8080
    logger.info(f"Starting server on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
    logger.info("Server started successfully")
