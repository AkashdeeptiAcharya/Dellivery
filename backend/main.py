
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from fastapi import Depends

from database import get_db
from models import Company
from sync_service import sync_ndrs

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

@app.get("/api/companies")
def get_companies(db: Session = Depends(get_db)):
    companies = db.query(Company).all()

    return companies

@app.post("/api/sync/ndrs")
def synchronize_ndrs(
    db: Session = Depends(get_db),
):
    result = sync_ndrs(
        db=db,
        status="open",
        per_page=5,
        max_pages=1,
    )

    return {
        "message": "NDR synchronization completed",
        "results": result,
    }