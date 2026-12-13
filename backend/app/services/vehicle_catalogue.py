"""Common makes and models for guest booking. Customers can still type a value."""

from __future__ import annotations

VEHICLE_CATALOGUE: dict[str, list[str]] = {
    "Toyota": [
        "Axio",
        "Allion",
        "Premio",
        "Fielder",
        "Corolla",
        "Vitz",
        "Wish",
        "RAV4",
        "Harrier",
        "Hilux",
        "Prado",
        "Land Cruiser",
        "Fortuner",
        "HiAce",
        "Probox",
        "Succeed",
        "Noah",
        "Voxy",
    ],
    "Nissan": [
        "Note",
        "Tiida",
        "X-Trail",
        "Juke",
        "Navara",
        "Patrol",
        "March",
        "Wingroad",
        "Serena",
        "Caravan",
    ],
    "Mazda": ["Demio", "Axela", "Atenza", "CX-5", "CX-3", "BT-50", "Premacy"],
    "Honda": ["Fit", "Civic", "Accord", "CR-V", "Vezel", "HR-V", "Insight"],
    "Subaru": ["Impreza", "Forester", "Outback", "XV", "Legacy", "Exiga"],
    "Mitsubishi": ["Lancer", "Outlander", "Pajero", "L200", "ASX", "RVR"],
    "Isuzu": ["D-Max", "MU-X", "NQR", "FRR"],
    "Suzuki": ["Swift", "Alto", "Vitara", "Jimny", "Ertiga"],
    "Mercedes-Benz": ["C-Class", "E-Class", "A-Class", "GLC", "GLE", "Sprinter"],
    "BMW": ["1 Series", "3 Series", "5 Series", "X1", "X3", "X5"],
    "Volkswagen": ["Golf", "Polo", "Tiguan", "Passat", "Amarok"],
    "Ford": ["Ranger", "Everest", "Focus", "Fiesta", "EcoSport"],
    "Hyundai": ["Tucson", "Santa Fe", "i10", "i20", "Elantra", "H1"],
    "Kia": ["Sportage", "Sorento", "Picanto", "Rio", "Seltos"],
    "Land Rover": ["Discovery", "Defender", "Range Rover", "Freelander"],
    "Peugeot": ["208", "2008", "3008", "Partner"],
    "Audi": ["A3", "A4", "A6", "Q3", "Q5", "Q7"],
    "Jeep": ["Wrangler", "Cherokee", "Compass", "Grand Cherokee"],
    "Other": [],
}


def catalogue_payload(extra: list[tuple[str, str]] | None = None) -> list[dict[str, object]]:
    merged: dict[str, list[str]] = {make: list(models) for make, models in VEHICLE_CATALOGUE.items()}
    for make, model in extra or []:
        make_name = (make or "").strip()
        model_name = (model or "").strip()
        if not make_name:
            continue
        bucket = merged.setdefault(make_name, [])
        if model_name and model_name not in bucket:
            bucket.append(model_name)
    return [{"name": make, "models": models} for make, models in merged.items()]
