"""
Seed data script.
Creates demo data: users, customers, cost centers, vehicles, subscriptions, invoices, payments.
Usage: python scripts/seed_data.py
"""
from __future__ import annotations

import logging
import os
import random
import sys
from datetime import date, timedelta
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.core.database import init_db, session_scope
from app.core.security import Role, hash_password
from app.models.cost_center import CostCenter
from app.models.customer import Customer
from app.models.subscription import Subscription as Sub
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.cost_center import CostCenterCreate
from app.schemas.customer import CustomerCreate
from app.schemas.invoice import InvoiceCreate, InvoiceItemCreate
from app.schemas.payment import PaymentCreate
from app.schemas.subscription import SubscriptionCreate
from app.schemas.vehicle import VehicleCreate
from app.services.cost_center_service import CostCenterService
from app.services.customer_service import CustomerService
from app.services.invoice_service import InvoiceService
from app.services.payment_service import PaymentService
from app.services.subscription_service import SubscriptionService
from app.services.vehicle_service import VehicleService

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s")
log = logging.getLogger("seed")
random.seed(42)

USERS = [
    {"email": "admin@erp.local",   "full_name": "Anna Bauer (Admin)",     "password": "Admin123!",   "role": Role.ADMIN},
    {"email": "analyst@erp.local", "full_name": "Markus Klein (Analyst)", "password": "Analyst123!", "role": Role.ANALYST},
    {"email": "viewer@erp.local",  "full_name": "Julia Weber (Viewer)",   "password": "Viewer123!",  "role": Role.VIEWER},
]

CUSTOMERS = [
    {"name": "Deutsche Bahn AG",                "legal_form": "AG",   "email": "billing@db.de",    "city": "Berlin",       "country": "DE", "industry": "Transport",  "payment_terms": "NET30", "customer_segment": "VIP",     "credit_limit": 500000},
    {"name": "Siemens Mobility GmbH",          "legal_form": "GmbH", "email": "ap@siemens.com",   "city": "München",      "country": "DE", "industry": "Mobility",   "payment_terms": "NET60", "customer_segment": "VIP",     "credit_limit": 750000},
    {"name": "BMW Group",                       "legal_form": "AG",   "email": "fleet@bmw.de",     "city": "München",      "country": "DE", "industry": "Automotive", "payment_terms": "NET30", "customer_segment": "FLEET",   "credit_limit": 600000},
    {"name": "Volkswagen Financial Services",  "legal_form": "AG",   "email": "lease@vwfs.de",    "city": "Braunschweig", "country": "DE", "industry": "Finance",    "payment_terms": "NET30", "customer_segment": "FLEET",   "credit_limit": 800000},
    {"name": "DHL Express Germany",            "legal_form": "GmbH", "email": "faktura@dhl.de",   "city": "Bonn",         "country": "DE", "industry": "Logistics",  "payment_terms": "NET14", "customer_segment": "STANDARD", "credit_limit": 200000},
    {"name": "Allianz SE",                     "legal_form": "SE",   "email": "p2p@allianz.de",   "city": "München",      "country": "DE", "industry": "Insurance",  "payment_terms": "NET30", "customer_segment": "STANDARD", "credit_limit": 300000},
    {"name": "Lufthansa Technik AG",           "legal_form": "AG",   "email": "ap@lht.de",        "city": "Hamburg",      "country": "DE", "industry": "Aviation",   "payment_terms": "NET30", "customer_segment": "STANDARD", "credit_limit": 400000},
    {"name": "Bosch Mobility Solutions",       "legal_form": "GmbH", "email": "billing@bosch.de", "city": "Stuttgart",    "country": "DE", "industry": "Mobility",   "payment_terms": "NET30", "customer_segment": "STANDARD", "credit_limit": 250000},
]

COST_CENTERS = [
    {"name": "Finance & Controlling", "department": "Finance",    "responsible_person": "Anna Bauer",   "annual_budget": 250000,  "controlling_area": "0001"},
    {"name": "IT & Digital",          "department": "IT",         "responsible_person": "Markus Klein", "annual_budget": 800000,  "controlling_area": "0001"},
    {"name": "Sales EMEA",            "department": "Sales",      "responsible_person": "Julia Weber",  "annual_budget": 500000,  "controlling_area": "0001"},
    {"name": "Marketing",             "department": "Marketing",  "responsible_person": "Tom Richter",  "annual_budget": 350000,  "controlling_area": "0001"},
    {"name": "Operations",            "department": "Operations", "responsible_person": "Lena Maier",   "annual_budget": 600000,  "controlling_area": "0001"},
    {"name": "Mobility Fleet",        "department": "Mobility",   "responsible_person": "Felix Wolf",   "annual_budget": 1200000, "controlling_area": "0001"},
]

VEHICLES = [
    {"vin": "WBAJB1C50JB084211", "license_plate": "B-MX 1234", "make": "BMW",       "model": "X3 xDrive30e",  "model_year": 2024, "segment": "SUV",     "fuel_type": "HYBRID",    "color": "Black",  "acquisition_cost": 65000, "monthly_depreciation": 1100, "current_value": 52000, "odometer_km": 12000, "home_location": "Berlin"},
    {"vin": "WAUZZZ8K9DA084223", "license_plate": "B-MX 5678", "make": "Audi",      "model": "Q4 e-tron",     "model_year": 2024, "segment": "SUV",     "fuel_type": "ELECTRIC", "color": "White",  "acquisition_cost": 62000, "monthly_depreciation": 1050, "current_value": 48000, "odometer_km":  8000, "home_location": "Berlin"},
    {"vin": "VF38FPHWMGL084224", "license_plate": "M-MA 1111", "make": "Peugeot",   "model": "3008 Hybrid",   "model_year": 2023, "segment": "SUV",     "fuel_type": "HYBRID",    "color": "Grey",   "acquisition_cost": 38000, "monthly_depreciation":  650, "current_value": 28000, "odometer_km": 22000, "home_location": "München"},
    {"vin": "WF0FXXWPCFGE08421", "license_plate": "M-MA 2222", "make": "Ford",      "model": "Kuga PHEV",     "model_year": 2024, "segment": "SUV",     "fuel_type": "HYBRID",    "color": "Blue",   "acquisition_cost": 42000, "monthly_depreciation":  700, "current_value": 33000, "odometer_km":  9500, "home_location": "München"},
    {"vin": "VSSZZZ5FZGR084226", "license_plate": "HH-MO 7777","make": "SEAT",      "model": "Leon 1.5 TSI",  "model_year": 2023, "segment": "COMPACT", "fuel_type": "GASOLINE",  "color": "Red",    "acquisition_cost": 22000, "monthly_depreciation":  380, "current_value": 14000, "odometer_km": 35000, "home_location": "Hamburg"},
    {"vin": "WAUZZZGY3MA084227", "license_plate": "HH-MO 8888","make": "Audi",      "model": "A3 Sportback",  "model_year": 2024, "segment": "COMPACT", "fuel_type": "GASOLINE",  "color": "Black",  "acquisition_cost": 35000, "monthly_depreciation":  600, "current_value": 28000, "odometer_km":  5000, "home_location": "Hamburg"},
    {"vin": "VR3F35GW5MY084228", "license_plate": "K-BC 3333", "make": "Peugeot",   "model": "208 e-208",     "model_year": 2024, "segment": "COMPACT", "fuel_type": "ELECTRIC", "color": "Yellow", "acquisition_cost": 32000, "monthly_depreciation":  550, "current_value": 26000, "odometer_km":  6500, "home_location": "Köln"},
    {"vin": "TMBJC7NY8HF084229", "license_plate": "K-BC 4444", "make": "Skoda",     "model": "Enyaq iV 60",  "model_year": 2023, "segment": "SUV",     "fuel_type": "ELECTRIC", "color": "Silver", "acquisition_cost": 45000, "monthly_depreciation":  750, "current_value": 32000, "odometer_km": 18000, "home_location": "Köln"},
    {"vin": "WP1AA29Y5LDA08423", "license_plate": "S-LU 5555", "make": "Porsche",   "model": "Macan",         "model_year": 2024, "segment": "LUXURY",  "fuel_type": "GASOLINE",  "color": "Black",  "acquisition_cost": 75000, "monthly_depreciation": 1300, "current_value": 62000, "odometer_km":  3500, "home_location": "Stuttgart"},
    {"vin": "W1N0G8DB5MF084231", "license_plate": "F-MT 6666", "make": "Mercedes",  "model": "EQB 250",       "model_year": 2024, "segment": "SUV",     "fuel_type": "ELECTRIC", "color": "White",  "acquisition_cost": 55000, "monthly_depreciation":  950, "current_value": 45000, "odometer_km":  7000, "home_location": "Frankfurt"},
    {"vin": "1FTFW1ET5DFC08432", "license_plate": "B-VN 1010", "make": "VW",        "model": "Caddy Cargo",   "model_year": 2024, "segment": "VAN",     "fuel_type": "DIESEL",    "color": "White",  "acquisition_cost": 32000, "monthly_depreciation":  550, "current_value": 27000, "odometer_km":  4000, "home_location": "Berlin"},
    {"vin": "WBA8E9G59GNU08433", "license_plate": "B-VN 2020", "make": "BMW",       "model": "iX1 xDrive30",  "model_year": 2024, "segment": "SUV",     "fuel_type": "ELECTRIC", "color": "Black",  "acquisition_cost": 58000, "monthly_depreciation": 1000, "current_value": 47000, "odometer_km":  5500, "home_location": "Berlin"},
]


def _seed_users() -> None:
    with session_scope() as db:
        if db.query(User).count() > 0:
            log.info("Users exist, skipping"); return
        for u in USERS:
            db.add(User(email=u["email"], full_name=u["full_name"],
                        hashed_password=hash_password(u["password"]),
                        role=u["role"].value))
    log.info("Seeded %d users", len(USERS))


def _seed_cost_centers() -> list[int]:
    ids: list[int] = []
    svc = CostCenterService(actor="seed")
    for cc in COST_CENTERS:
        try:
            c = svc.create(CostCenterCreate(**cc))
            ids.append(c.id)
        except Exception:
            break
    if not ids:
        with session_scope() as db:
            ids = [c.id for c in db.query(CostCenter).all()]
    log.info("Cost centers: %d", len(ids))
    return ids


def _seed_customers() -> list[int]:
    ids: list[int] = []
    svc = CustomerService(actor="seed")
    for cu in CUSTOMERS:
        try:
            c = svc.create(CustomerCreate(**cu))
            ids.append(c.id)
        except Exception:
            break
    if not ids:
        with session_scope() as db:
            ids = [c.id for c in db.query(Customer).all()]
    log.info("Customers: %d", len(ids))
    return ids


def _seed_vehicles() -> list[int]:
    ids: list[int] = []
    svc = VehicleService(actor="seed")
    for v in VEHICLES:
        try:
            x = svc.create(VehicleCreate(**v))
            ids.append(x.id)
        except Exception:
            break
    if not ids:
        with session_scope() as db:
            ids = [v.id for v in db.query(Vehicle).all()]
    log.info("Vehicles: %d", len(ids))
    return ids


def _seed_subs_and_invoices(cids: list[int], vids: list[int], ccs: list[int]) -> None:
    from app.models.subscription import BillingCycle

    with session_scope() as db:
        if db.query(Sub).count() > 0:
            log.info("Subs exist, skipping"); return

    svc = SubscriptionService(actor="seed")
    inv_svc = InvoiceService(actor="seed")
    pay_svc = PaymentService(actor="seed")
    today = date.today()
    cc_mob = ccs[5] if len(ccs) > 5 else None

    for i, cid in enumerate(cids[:6]):
        vid = vids[i] if i < len(vids) else None
        start = today - timedelta(days=180)
        end = today + timedelta(days=180)
        rate = random.choice([399, 499, 599, 699, 799, 899])

        sub = svc.create(SubscriptionCreate(
            customer_id=cid, vehicle_id=vid, plan_type="ALL_INCLUSIVE",
            monthly_rate=Decimal(str(rate)), included_km_per_month=1500,
            extra_km_rate=Decimal("0.25"), start_date=start, end_date=end,
            term_months=12, notice_period_days=30, auto_renew="YES",
            notes="Auto-generated seed subscription"))
        svc.activate(sub.id)

        with session_scope() as db:
            cycles = (db.query(BillingCycle)
                        .filter(BillingCycle.subscription_id == sub.id)
                        .order_by(BillingCycle.cycle_number.asc()).limit(5).all())

        for bc in cycles:
            try:
                inv = inv_svc.create(InvoiceCreate(
                    customer_id=cid, cost_center_id=cc_mob, subscription_id=sub.id,
                    invoice_type="F2", invoice_date=bc.period_end,
                    due_date=bc.period_end + timedelta(days=30),
                    posting_date=bc.period_end, currency="EUR",
                    reference=f"SUB-{sub.subscription_number}-{bc.cycle_number}",
                    notes=f"Monthly subscription - cycle {bc.cycle_number}",
                    items=[InvoiceItemCreate(
                        line_number=1, material_number="SVC-SUB",
                        description=f"Subscription {sub.subscription_number} cycle {bc.cycle_number}",
                        quantity=Decimal("1"), unit="MON", unit_price=Decimal(str(rate)),
                        tax_rate=Decimal("19.00"), gl_account="800000",
                        cost_center_id=cc_mob)]))
                inv_svc.post(inv.id)
                if random.random() < 0.7:
                    pay_svc.create(PaymentCreate(
                        customer_id=cid,
                        payment_date=bc.period_end + timedelta(days=random.randint(5, 25)),
                        amount=inv.gross_amount, currency="EUR",
                        payment_method=random.choice(["BANK_TRANSFER", "SEPA", "DIRECT_DEBIT"]),
                        reference=f"Auto-pay {inv.invoice_number}",
                        allocations=[{"invoice_id": inv.id, "allocated_amount": inv.gross_amount}],
                    ))
            except Exception as e:
                log.warning("Cycle invoice failed: %s", e)

    log.info("Subscriptions/invoices/payments seeded")


def main() -> int:
    log.info("=== Initializing DB ===")
    init_db()
    _seed_users()
    ccs = _seed_cost_centers()
    custs = _seed_customers()
    vids = _seed_vehicles()
    _seed_subs_and_invoices(custs, vids, ccs)
    log.info("=== Seed completed ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
