
from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from models import Company, Shipment, ShipmentEvent
from tms_client import TMSClient


def parse_tms_timestamp(value: str):
    """Parse an ISO 8601 timestamp returned by the TMS."""

    if not value:
        return None

    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def get_or_create_company(db: Session, company_name: str):
    """Find an existing company or create a new one."""

    company = (
        db.query(Company)
        .filter(Company.name == company_name)
        .first()
    )

    if company:
        return company

    company = Company(name=company_name)
    db.add(company)
    db.flush()

    return company


def get_or_create_shipment(db: Session, ndr: dict):
    """Create or update a shipment using the latest TMS NDR data."""

    shipment = (
        db.query(Shipment)
        .filter(Shipment.awb == ndr["awb"])
        .first()
    )

    company = get_or_create_company(db, ndr["brand"])
    customer = ndr.get("customer") or {}

    cod_amount = ndr.get("cod_amount")
    cod_amount = (
        Decimal(str(cod_amount))
        if cod_amount is not None
        else None
    )

    ndr_timestamp = parse_tms_timestamp(
        ndr.get("attempted_at")
    )

    if shipment:
        # Only update the summary when this NDR is newer.
        is_newer = (
            ndr_timestamp is not None
            and (
                shipment.latest_ndr_at is None
                or ndr_timestamp > shipment.latest_ndr_at
            )
        )

        if is_newer:
            shipment.company_id = company.id
            shipment.failure_reason = ndr.get("reason_code")
            shipment.courier_remark = ndr.get("courier_remark")
            shipment.attempt_number = ndr.get("attempt_no", 1)
            shipment.payment_mode = ndr.get("payment_mode")
            shipment.cod_amount = cod_amount
            shipment.customer_name = customer.get("name")
            shipment.preferred_language = customer.get(
                "preferred_language"
            )
            shipment.latest_ndr_at = ndr_timestamp

        return shipment, False

    shipment = Shipment(
        awb=ndr["awb"],
        company_id=company.id,
        status="NDR",
        failure_reason=ndr.get("reason_code"),
        courier_remark=ndr.get("courier_remark"),
        attempt_number=ndr.get("attempt_no", 1),
        payment_mode=ndr.get("payment_mode"),
        cod_amount=cod_amount,
        customer_name=customer.get("name"),
        preferred_language=customer.get(
            "preferred_language"
        ),
        latest_ndr_at=ndr_timestamp,
    )

    db.add(shipment)
    db.flush()

    return shipment, True


def record_ndr_event(db: Session, shipment: Shipment, ndr: dict):
    """Record an NDR event using its unique TMS identifier."""

    ndr_id = ndr.get("ndr_id")

    if not ndr_id:
        raise ValueError("NDR is missing its unique ndr_id")

    existing_event = (
        db.query(ShipmentEvent)
        .filter(ShipmentEvent.tms_ndr_id == ndr_id)
        .first()
    )

    if existing_event:
        return existing_event, False

    event_data = {
        "ndr_id": ndr_id,
        "reason_code": ndr.get("reason_code"),
        "attempt_number": ndr.get("attempt_no"),
        "payment_mode": ndr.get("payment_mode"),
        "attempted_at": ndr.get("attempted_at"),
    }

    event = ShipmentEvent(
        shipment_id=shipment.id,
        tms_ndr_id=ndr_id,
        event_type="NDR_CREATED",
        description=(
            f"Delivery failed: "
            f"{ndr.get('reason_code', 'Unknown reason')}"
        ),
        event_data=event_data,
        source="tms",
    )

    db.add(event)
    db.flush()

    return event, True


def sync_ndrs(db: Session, status="open", per_page=50, max_pages=None):
    """Fetch NDR pages and synchronize them into Dellivery."""

    client = TMSClient()

    stats = {
        "pages_processed": 0,
        "shipments_created": 0,
        "shipments_updated": 0,
        "events_created": 0,
        "events_skipped": 0,
    }

    page = 1
    seen_awbs = set()

    try:
        while page is not None and (
            max_pages is None
            or stats["pages_processed"] < max_pages
        ):
            result = client.get_ndrs(
                status=status,
                page=page,
                per_page=per_page,
            )

            ndrs = result.get("data", [])

            for ndr in ndrs:
                shipment, created = get_or_create_shipment(db, ndr)

                awb = ndr["awb"]

                # Count each shipment only once per sync run.
                if awb not in seen_awbs:
                    if created:
                        stats["shipments_created"] += 1
                    else:
                        stats["shipments_updated"] += 1

                    seen_awbs.add(awb)

                _, event_created = record_ndr_event(
                    db,
                    shipment,
                    ndr,
                )

                if event_created:
                    stats["events_created"] += 1
                else:
                    stats["events_skipped"] += 1

            db.commit()

            stats["pages_processed"] += 1
            page = result.get("next_page")

    except Exception:
        db.rollback()
        raise

    return stats
