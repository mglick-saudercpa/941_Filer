from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any
from uuid import uuid4

from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

DATA_DIR = Path("data")
CLIENTS_FILE = DATA_DIR / "clients.json"


@dataclass
class Client941:
    id: str
    business_name: str
    ein: str
    quarter: str
    year: int
    wages_tips: str
    federal_withholding: str
    social_security_wages: str
    medicare_wages: str
    taxable_social_security_tips: str
    adjustments: str
    deposits: str


def q(value: str) -> Decimal:
    return Decimal(value or "0").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def money(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):,.2f}"


def load_clients() -> list[Client941]:
    if not CLIENTS_FILE.exists():
        return []
    raw = json.loads(CLIENTS_FILE.read_text())
    return [Client941(**item) for item in raw]


def save_clients(clients: list[Client941]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    CLIENTS_FILE.write_text(json.dumps([asdict(c) for c in clients], indent=2))


def find_client(client_id: str) -> Client941 | None:
    return next((c for c in load_clients() if c.id == client_id), None)


def form_to_client(form: dict[str, Any], existing_id: str | None = None) -> Client941:
    return Client941(
        id=existing_id or str(uuid4()),
        business_name=form["business_name"].strip(),
        ein=form["ein"].strip(),
        quarter=form["quarter"],
        year=int(form["year"]),
        wages_tips=form["wages_tips"],
        federal_withholding=form["federal_withholding"],
        social_security_wages=form["social_security_wages"],
        medicare_wages=form["medicare_wages"],
        taxable_social_security_tips=form["taxable_social_security_tips"],
        adjustments=form["adjustments"],
        deposits=form["deposits"],
    )


def calculate_941(client: Client941) -> dict[str, str]:
    wages_tips = q(client.wages_tips)
    federal_withholding = q(client.federal_withholding)
    social_security_wages = q(client.social_security_wages)
    medicare_wages = q(client.medicare_wages)
    taxable_social_security_tips = q(client.taxable_social_security_tips)
    adjustments = q(client.adjustments)
    deposits = q(client.deposits)

    social_security_tax = social_security_wages * Decimal("0.124")
    social_security_tips_tax = taxable_social_security_tips * Decimal("0.124")
    medicare_tax = medicare_wages * Decimal("0.029")

    total_taxes_before_adjustments = (
        federal_withholding + social_security_tax + social_security_tips_tax + medicare_tax
    )
    total_taxes_after_adjustments = total_taxes_before_adjustments + adjustments

    if deposits >= total_taxes_after_adjustments:
        balance_due = Decimal("0")
        overpayment = deposits - total_taxes_after_adjustments
    else:
        balance_due = total_taxes_after_adjustments - deposits
        overpayment = Decimal("0")

    return {
        "line_2_wages_tips": money(wages_tips),
        "line_3_withholding": money(federal_withholding),
        "line_5a_social_security_wages": money(social_security_wages),
        "line_5a_tax": money(social_security_tax),
        "line_5b_social_security_tips": money(taxable_social_security_tips),
        "line_5b_tax": money(social_security_tips_tax),
        "line_5c_medicare_wages": money(medicare_wages),
        "line_5c_tax": money(medicare_tax),
        "line_6_total_taxes_before_adjustments": money(total_taxes_before_adjustments),
        "line_8_adjustments": money(adjustments),
        "line_10_total_taxes_after_adjustments": money(total_taxes_after_adjustments),
        "line_13_deposits": money(deposits),
        "line_14_balance_due": money(balance_due),
        "line_15_overpayment": money(overpayment),
    }


@app.get("/")
def index() -> str:
    clients = sorted(load_clients(), key=lambda c: (c.year, c.quarter, c.business_name), reverse=True)
    return render_template("index.html", clients=clients)


@app.route("/client/new", methods=["GET", "POST"])
def new_client() -> str:
    if request.method == "POST":
        clients = load_clients()
        clients.append(form_to_client(request.form))
        save_clients(clients)
        return redirect(url_for("index"))
    return render_template("client_form.html", client=None)


@app.route("/client/<client_id>/edit", methods=["GET", "POST"])
def edit_client(client_id: str) -> str:
    clients = load_clients()
    existing = next((c for c in clients if c.id == client_id), None)
    if existing is None:
        return redirect(url_for("index"))

    if request.method == "POST":
        updated = form_to_client(request.form, existing_id=client_id)
        clients = [updated if c.id == client_id else c for c in clients]
        save_clients(clients)
        return redirect(url_for("review", client_id=client_id))

    return render_template("client_form.html", client=existing)


@app.get("/client/<client_id>/review")
def review(client_id: str) -> str:
    client = find_client(client_id)
    if client is None:
        return redirect(url_for("index"))
    results = calculate_941(client)
    return render_template("review.html", client=client, results=results)


if __name__ == "__main__":
    app.run(debug=True)
