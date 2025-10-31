from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..dependencies import get_credential_service
from ..models import Credential
from ..schemas import CredentialCreate, CredentialResponse
from ..services.credential_service import CredentialService
from ..auth import get_current_user_id

router = APIRouter()

@router.post("/", response_model=CredentialResponse)
async def create_credential(
    credential: CredentialCreate,
    service: CredentialService = Depends(get_credential_service),
    user_id: str = Depends(get_current_user_id)
):
    """Create a new credential"""
    # Override user_id from JWT token
    credential.user_id = user_id
    return service.create_credential(credential)

@router.get("/", response_model=List[CredentialResponse])
async def get_credentials(
    service: CredentialService = Depends(get_credential_service),
    user_id: str = Depends(get_current_user_id)
):
    """Get user credentials"""
    return service.get_user_credentials(user_id)

@router.delete("/{credential_id}")
async def delete_credential(
    credential_id: str,
    service: CredentialService = Depends(get_credential_service)
):
    """Delete a credential"""
    success = service.delete_credential(credential_id)
    if not success:
        raise HTTPException(status_code=404, detail="Credential not found")
    return {"message": "Credential deleted successfully"}