
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Dellivery API",
    description="NDR rescue and delivery resolution platform",
    version="1.0.0",
)

# Allow our React frontend to communicate with the backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check():
    return {
        "status": "operational",
        "service": "Dellivery API",
    }


@app.get("/api/health")
def api_health():
    return {
        "status": "healthy",
        "service": "backend",
    }
