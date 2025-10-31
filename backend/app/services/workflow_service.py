from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from ..models import Workflow , WorkflowExecution
from ..schemas import WorkflowCreate, WorkflowUpdate, WorkflowResponse

class WorkflowService:
    def __init__(self, db: Session):
        self.db = db

    def create_workflow(self, workflow_data: WorkflowCreate) -> WorkflowResponse:
        """Create a new workflow"""
        db_workflow = Workflow(
            user_id=workflow_data.user_id,
            name=workflow_data.name,
            description=workflow_data.description,
            definition=workflow_data.definition,
            status="DRAFT"
        )
        self.db.add(db_workflow)
        self.db.commit()
        self.db.refresh(db_workflow)
        return WorkflowResponse.model_validate(db_workflow)

    def get_workflow(self, workflow_id: str) -> Optional[WorkflowResponse]:
        """Get a workflow by ID"""
        db_workflow = self.db.query(Workflow).filter(Workflow.id == workflow_id).first()
        if not db_workflow:
            return None
        return WorkflowResponse.model_validate(db_workflow)

    def get_user_workflows(self, user_id: str, skip: int = 0, limit: int = 100) -> List[WorkflowResponse]:
        """Get workflows for a user"""
        db_workflows = (
            self.db.query(Workflow)
            .filter(Workflow.user_id == user_id)
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [WorkflowResponse.model_validate(workflow) for workflow in db_workflows]


    def get_user_workflows_count(self, user_id: str) -> int:
        """Get total count of workflows for a user"""
        return (
            self.db.query(Workflow)
            .filter(Workflow.user_id == user_id)
            .count()
        )

    def update_workflow(self, workflow_id: str, workflow_update: WorkflowUpdate) -> Optional[WorkflowResponse]:
        """Update a workflow"""
        db_workflow = self.db.query(Workflow).filter(Workflow.id == workflow_id).first()
        if not db_workflow:
            return None

        update_data = workflow_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_workflow, field, value)

        db_workflow.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(db_workflow)
        return WorkflowResponse.model_validate(db_workflow)


    def delete_workflow(self, workflow_id: str) -> bool:
        """Delete a workflow and all related records"""
        db_workflow = self.db.query(Workflow).filter(Workflow.id == workflow_id).first()
        if not db_workflow:
            return False

        self.db.delete(db_workflow)
        self.db.commit()
        return True