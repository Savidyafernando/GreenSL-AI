import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from green_assessment.api import init_green_assessment, router
from green_assessment.services.uda_model_inference import model_directory


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_green_assessment()
    if not (model_directory() / "model.safetensors").is_file():
        logging.getLogger(__name__).warning(
            "DistilBERT V1 weights are missing. Place the authorized local model at %s. "
            "No model will be downloaded automatically.", model_directory()
        )
    yield


app = FastAPI(title="GreenSL-AI", version="0.1.0", lifespan=lifespan)
origins = os.getenv(
    "CORS_ORIGINS", "http://localhost:3100,http://127.0.0.1:3100"
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router, prefix="/api/green-assessment")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "application": "GreenSL-AI",
        "model_version": "distilbert_v1",
        "model_weights_present": (model_directory() / "model.safetensors").is_file(),
    }
