from fastapi import APIRouter

router = APIRouter()


@router.get('/')
def list_consent_records():
    return []
