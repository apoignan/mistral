from datetime import datetime

from db.engine import get_session_maker
from db.models.mentaal_result import MentaalResult
from env.workflows import env as workflows_env
from fastapi import APIRouter
from mistralai_capabilities.workflows.client import get_client
from pydantic import BaseModel, Field
from sqlmodel import select

router = APIRouter(tags=["mentaal"])


class MentaalImportRequest(BaseModel):
    patient_url: str = Field(min_length=1)


class MentaalImportStartResponse(BaseModel):
    execution_id: str


class MentaalResultResponse(BaseModel):
    source_url: str
    patient_url: str
    title: str
    content: str
    updated_at: datetime


@router.post("/import", operation_id="mentaal_import")
async def mentaal_import(data: MentaalImportRequest) -> MentaalImportStartResponse:
    client = await get_client()
    response = await client.workflows.execute_workflow_async(
        workflow_identifier="import_mentaal_pdfs",
        input=data.model_dump(mode="json"),
        wait_for_result=False,
        deployment_name=workflows_env.deployment_name,
    )
    return MentaalImportStartResponse(execution_id=response.execution_id)


@router.get("/results", operation_id="mentaal_results")
async def mentaal_results() -> list[MentaalResultResponse]:
    async with get_session_maker()() as session:
        result = await session.execute(select(MentaalResult).order_by(MentaalResult.updated_at.desc()))
        items = result.scalars().all()
    return [MentaalResultResponse(**item.model_dump()) for item in items]
