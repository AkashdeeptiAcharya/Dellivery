
from fastapi import FastAPI, Depends, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy.orm import Session

import httpx

from database import get_db
from models import Company, Shipment
from sync_service import sync_ndrs
from evaluation_service import create_evaluation_conversation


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


# -------------------------
# REQUEST MODELS
# -------------------------

class EvaluationConversationRequest(BaseModel):
    awb: str = Field(min_length=1, max_length=100)
    tms_api_key: SecretStr = Field(min_length=1)


# -------------------------
# HEALTH CHECKS
# -------------------------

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


# -------------------------
# COMPANIES
# -------------------------

@app.get("/api/companies")
def get_companies(db: Session = Depends(get_db)):
    companies = db.query(Company).all()
    return companies


# -------------------------
# SHIPMENTS
# -------------------------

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


# -------------------------
# TMS SYNCHRONIZATION
# -------------------------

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


# -------------------------
# EVALUATION API
# -------------------------

@app.post("/api/eval/conversations")
def start_evaluation_conversation(
    request: EvaluationConversationRequest,
    db: Session = Depends(get_db),
):
    try:
        result = create_evaluation_conversation(
            db=db,
            awb=request.awb,
            api_key=request.tms_api_key.get_secret_value(),
        )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except httpx.HTTPStatusError as error:
        status_code = error.response.status_code

        # Do not expose the upstream response body or credentials.
        if status_code in {401, 403}:
            raise HTTPException(
                status_code=401,
                detail="TMS authentication failed.",
            )

        if status_code == 404:
            raise HTTPException(
                status_code=404,
                detail="The requested TMS resource was not found.",
            )

        raise HTTPException(
            status_code=502,
            detail="The TMS service could not complete the request.",
        )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Could not communicate with the TMS service.",
        )
