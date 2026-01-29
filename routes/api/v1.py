import app.schemas as schemas
from fastapi import APIRouter, Depends

from app.controllers.SampleController import sampleController

router = APIRouter()

@router.post("/test")
async def endpoint_test(input: schemas.Item):
    return await sampleController.call(input.text)
