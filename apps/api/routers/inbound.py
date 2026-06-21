from fastapi import APIRouter

router = APIRouter()


@router.post('/')
def receive_inbound_message():
    return {"accepted": True}
