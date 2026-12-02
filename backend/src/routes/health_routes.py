from fastapi import APIRouter

from src.controllers import health_controller
from src.schemas.common_schema import ApiResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=ApiResponse[None])
def health() -> ApiResponse[None]:
    return health_controller.get_health()
