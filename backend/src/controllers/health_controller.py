from src.schemas.common_schema import ApiResponse


def get_health() -> ApiResponse[None]:
    return ApiResponse[None](success=True, message="TrustDoc AI backend is running")
