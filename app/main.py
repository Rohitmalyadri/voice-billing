from __future__ import annotations

import io
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app.billing.money import from_paise, to_paise
from app.config import settings
from app.db import (
    Bill,
    engine,
    get_settings,
    hash_pin,
    initialize_database,
    next_bill_number,
    verify_pin,
)
from app.nlp.parser import parse

ROOT = Path(__file__).parent
templates = Jinja2Templates(directory=str(ROOT / "templates"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="Voice Billing", lifespan=lifespan)
app.add_middleware(
    SessionMiddleware, secret_key=settings.secret_key, https_only=settings.app_env == "production"
)
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")


def require_login(request: Request) -> None:
    if not request.session.get("authenticated"):
        raise HTTPException(status_code=401, detail="Sign in required")


@app.get("/health")
async def health() -> dict[str, bool]:
    return {"ok": True}


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html")


@app.post("/login")
async def login(request: Request):
    form = await request.form()
    pin = str(form.get("pin", "")).strip()
    with Session(engine) as session:
        shop = get_settings(session)
        valid = verify_pin(pin, shop.pin_hash, settings.app_pin)
    if not valid:
        return templates.TemplateResponse(
            request, "login.html", {"error": "Incorrect PIN."}, status_code=401
        )
    request.session["authenticated"] = True
    return RedirectResponse("/", status_code=303)


@app.post("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    if not request.session.get("authenticated"):
        return RedirectResponse("/login", status_code=303)
    with Session(engine) as session:
        shop = get_settings(session)
        bill_no = next_bill_number(session)
        return templates.TemplateResponse(
            request, "billing.html", {"shop": shop, "bill_no": bill_no}
        )


@app.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request):
    if not request.session.get("authenticated"):
        return RedirectResponse("/login", status_code=303)
    with Session(engine) as session:
        shop = get_settings(session)
        return templates.TemplateResponse(request, "settings.html", {"shop": shop})


@app.post("/api/parse")
async def parse_api(request: Request):
    require_login(request)
    body = await request.json()
    text = str(body.get("text", "")).strip()
    if not text:
        raise HTTPException(422, "Transcript is required")
    lines = parse(text)
    return {
        "lines": [line.as_json() for line in lines],
        "needs_review": any(line.confidence < 0.8 for line in lines),
    }


@app.get("/api/settings")
async def settings_get(request: Request):
    require_login(request)
    with Session(engine) as session:
        shop = get_settings(session)
        return {
            key: getattr(shop, key)
            for key in ("shop_name", "address", "phone", "footer_text", "paper_size")
        }


@app.put("/api/settings")
async def settings_put(request: Request):
    require_login(request)
    body = await request.json()
    with Session(engine) as session:
        shop = get_settings(session)
        for key in ("shop_name", "address", "phone", "footer_text", "paper_size"):
            if key in body:
                value = str(body[key]).strip()
                if key == "paper_size" and value not in ("a4", "slip58", "slip80"):
                    raise HTTPException(422, "Invalid paper size")
                setattr(shop, key, value)
        session.add(shop)
        session.commit()
    return JSONResponse({"ok": True})


@app.post("/api/settings/pin")
async def change_pin(request: Request):
    require_login(request)
    body = await request.json()
    previous_pin = str(body.get("previous_pin", "")).strip()
    new_pin = str(body.get("new_pin", "")).strip()
    confirm_pin = str(body.get("confirm_pin", "")).strip()
    if not previous_pin or not new_pin or not confirm_pin:
        raise HTTPException(422, "All PIN fields are required.")
    if len(new_pin) < 4:
        raise HTTPException(422, "New PIN must be at least 4 characters.")
    if new_pin != confirm_pin:
        raise HTTPException(422, "New PIN and confirmation PIN do not match.")
    with Session(engine) as session:
        shop = get_settings(session)
        if not verify_pin(previous_pin, shop.pin_hash, settings.app_pin):
            raise HTTPException(400, "Previous PIN is incorrect.")
        if new_pin == previous_pin:
            raise HTTPException(422, "New PIN must be different from the previous PIN.")
        shop.pin_hash = hash_pin(new_pin)
        session.add(shop)
        session.commit()
    return JSONResponse({"ok": True, "message": "PIN updated successfully."})


@app.post("/api/bills")
async def save_bill(request: Request):
    require_login(request)
    body = await request.json()
    try:
        total = Decimal(str(body["total"]))
    except (KeyError, InvalidOperation):
        raise HTTPException(422, "A valid total is required") from None
    with Session(engine) as session:
        bill = Bill(bill_no=next_bill_number(session), total_paise=to_paise(total))
        session.add(bill)
        session.commit()
        return {"bill_no": bill.bill_no, "created_at": bill.created_at.isoformat()}


@app.get("/api/bills")
async def list_bills(request: Request, bill_date: date | None = None):
    require_login(request)
    with Session(engine) as session:
        rows = session.scalars(select(Bill).order_by(Bill.created_at.desc())).all()
    if bill_date:
        rows = [row for row in rows if row.created_at.date() == bill_date]
    return [
        {
            "bill_no": row.bill_no,
            "created_at": row.created_at.isoformat(),
            "total": str(from_paise(row.total_paise)),
        }
        for row in rows
    ]


@app.post("/api/bill/pdf")
async def bill_pdf(request: Request):
    require_login(request)
    body = await request.json()
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle("Bill")
    y = 800
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, y, str(body.get("shop_name", "My Shop")))
    y -= 35
    pdf.setFont("Helvetica", 11)
    for index, line in enumerate(body.get("lines", []), 1):
        pdf.drawString(50, y, f"{index}. {line.get('item', '')}")
        pdf.drawRightString(545, y, f"Rs. {line.get('line_total', '')}")
        y -= 20
        if y < 70:
            pdf.showPage()
            y = 800
    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawRightString(545, y - 15, f"Grand total: Rs. {body.get('total', '0.00')}")
    pdf.save()
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=bill.pdf"},
    )
