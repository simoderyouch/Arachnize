from sqlalchemy.orm import Session
from typing import List
from ..models import Credential
from ..schemas import CredentialCreate

class CredentialService:
    def __init__(self, db: Session):
        self.db = db

    def create_credential(self, credential_data: CredentialCreate) -> Credential:
        """Create a new credential"""
        db_credential = Credential(
            user_id=credential_data.user_id,
            name=credential_data.name,
            value=credential_data.value
        )
        self.db.add(db_credential)
        self.db.commit()
        self.db.refresh(db_credential)
        return db_credential

    def get_user_credentials(self, user_id: str) -> List[Credential]:
        """Get credentials for a user"""
        return (
            self.db.query(Credential)
            .filter(Credential.user_id == user_id)
            .all()
        )

    def delete_credential(self, credential_id: str) -> bool:
        """Delete a credential"""
        credential = self.db.query(Credential).filter(Credential.id == credential_id).first()
        if not credential:
            return False
        
        self.db.delete(credential)
        self.db.commit()
        return True