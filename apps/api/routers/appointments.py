from fastapi import APIRouter

router = APIRouter()


@router.get('/')
def list_appointments():
    return []
