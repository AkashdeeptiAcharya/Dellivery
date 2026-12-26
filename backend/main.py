
from fastapi import FastAPI, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import get_db
from models import Company, Shipment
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


@app.get("/api/shipments")
def get_shipments(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Shipment, Company.name.label("company_name"))
        .join(Company, Shipment.company_id == Company.id)
    )

    total = query.count()

    records = (
        query
        .order_by(Shipment.latest_ndr_at.desc().nullslast())
        .offset(offset)
        .limit(limit)
        .all()
    )

    items = []

    for shipment, company_name in records:
        items.append({
            "awb": shipment.awb,
            "company": company_name,
            "failure_reason": shipment.failure_reason,
            "courier_remark": shipment.courier_remark,
            "cod_amount": (
                float(shipment.cod_amount)
                if shipment.cod_amount is not None
                else None
            ),
            "attempt_number": shipment.attempt_number,
            "customer_name": shipment.customer_name,
            "preferred_language": shipment.preferred_language,
            "payment_mode": shipment.payment_mode,
            "latest_ndr_at": (
                shipment.latest_ndr_at.isoformat()
                if shipment.latest_ndr_at
                else None
            ),
            "opted_out": shipment.opted_out,
        })

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": items,
    }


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
