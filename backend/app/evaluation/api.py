"""Readiness checks and user-initiated live integration verification."""
from fastapi import APIRouter, Depends

from .core import EvaluationOptions, component_status, evaluate
from ..config import get_settings

router = APIRouter(prefix='/api/evaluation', tags=['End-to-end Verification — Phase 7'])


@router.get('/components')
def components():
    return component_status()


@router.post('/run')
async def run_evaluation(options: EvaluationOptions, settings=Depends(get_settings)):
    return await evaluate(options, settings)
