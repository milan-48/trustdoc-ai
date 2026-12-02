import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config.settings import settings
from src.routes import chat_routes, document_routes, health_routes, ollama_routes
from src.utils.exceptions import register_exception_handlers

app = FastAPI(title=settings.app_name)

# Must run before CORS is added so error responses still carry CORS headers.
register_exception_handlers(app)

# Only the local Next.js frontend needs browser access to this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_routes.router, prefix="/api")
app.include_router(ollama_routes.router, prefix="/api")
app.include_router(document_routes.router, prefix="/api")
app.include_router(chat_routes.router, prefix="/api")


if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.app_env == "development",
    )
