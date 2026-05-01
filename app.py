from __future__ import annotations

import json
from pathlib import Path

from flask import Flask, jsonify, render_template, request


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "emission_factors.json"


def load_dataset() -> dict:
    with DATA_PATH.open("r", encoding="utf-8") as dataset_file:
        return json.load(dataset_file)


DATASET = load_dataset()


def classify_footprint(total_daily: float) -> dict:
    benchmarks = DATASET["benchmarks"]
    if total_daily <= benchmarks["low_daily"]:
        return {
            "label": "Low Impact",
            "tone": "Your daily footprint is relatively efficient for the activities entered in this India-based calculator.",
        }
    if total_daily <= benchmarks["moderate_daily"]:
        return {
            "label": "Moderate Impact",
            "tone": "There is a solid opportunity to reduce emissions with a few practical changes at home or in daily travel.",
        }
    if total_daily <= benchmarks["high_daily"]:
        return {
            "label": "Elevated Impact",
            "tone": "Travel or electricity use is creating a noticeable carbon load each day for this India reference set.",
        }
    return {
        "label": "High Impact",
        "tone": "This pattern produces a high daily footprint and has strong reduction potential, especially through electricity savings.",
    }


def calculate_score(total_daily: float) -> int:
    score = max(0, min(100, round(100 - (total_daily * 5.5))))
    return score


def build_equivalencies(total_daily: float) -> list[dict]:
    yearly_total = total_daily * 365
    equivalents = [
        {
            "label": "Tree seedlings needed for 10 years",
            "value": round(yearly_total / 10.5, 1),
            "unit": "seedlings",
        },
        {
            "label": "Smartphone charges",
            "value": round((total_daily / 0.00822), 0),
            "unit": "charges",
        },
        {
            "label": "LED bulb hours",
            "value": round((total_daily / 0.01), 0),
            "unit": "hours",
        },
    ]
    return equivalents


def build_alternative_scenarios(distance: float, electricity_usage: float) -> list[dict]:
    electricity_factor = DATASET["electricity"]["grid_average"]["factor"]
    scenarios = []

    for mode, info in DATASET["transport"].items():
        total = distance * info["factor"] + electricity_usage * electricity_factor
        scenarios.append(
            {
                "mode": mode,
                "label": info["label"],
                "daily_total": round(total, 3),
                "accent": info["accent"],
            }
        )

    scenarios.sort(key=lambda item: item["daily_total"])
    return scenarios


def generate_suggestions(distance: float, transport_type: str, electricity_usage: float) -> list[dict]:
    transport = DATASET["transport"]
    current_factor = transport[transport_type]["factor"]
    suggestions: list[dict] = []

    cleaner_modes = [
        mode for mode, details in transport.items()
        if details["factor"] < current_factor
    ]
    if distance > 0 and cleaner_modes:
        best_mode = min(cleaner_modes, key=lambda mode: transport[mode]["factor"])
        saved = (current_factor - transport[best_mode]["factor"]) * distance
        suggestions.append(
            {
                "title": f"Shift some trips to {transport[best_mode]['label'].lower()}",
                "impact": round(saved, 2),
                "description": (
                    f"Switching your full daily distance from {transport[transport_type]['label'].lower()} "
                    f"to {transport[best_mode]['label'].lower()} could save about {saved:.2f} kgCO2e per day."
                ),
            }
        )

    if transport_type == "car" and distance > 5:
        partial_save = distance * current_factor * 0.4
        suggestions.append(
            {
                "title": "Combine trips or carpool",
                "impact": round(partial_save, 2),
                "description": (
                    "Reducing solo car travel by 40% through trip batching, ride sharing, or remote days "
                    f"could avoid about {partial_save:.2f} kgCO2e per day."
                ),
            }
        )

    if electricity_usage > 0:
        electricity_factor = DATASET["electricity"]["grid_average"]["factor"]
        energy_save = electricity_usage * 0.15 * electricity_factor
        suggestions.append(
            {
                "title": "Cut electricity use by 15%",
                "impact": round(energy_save, 2),
                "description": (
                    "Efficient lighting, switching off standby devices, and smarter cooling can lower "
                    f"your footprint by about {energy_save:.2f} kgCO2e per day."
                ),
            }
        )

    if electricity_usage >= 6:
        solar_save = electricity_usage * 0.3 * DATASET["electricity"]["grid_average"]["factor"]
        suggestions.append(
            {
                "title": "Replace part of grid use with renewables",
                "impact": round(solar_save, 2),
                "description": (
                    "Sourcing roughly 30% of your electricity from rooftop solar or another cleaner power option "
                    f"could reduce around {solar_save:.2f} kgCO2e per day."
                ),
            }
        )

    return suggestions[:4]


def calculate_result(distance: float, transport_type: str, electricity_usage: float) -> dict:
    transport_info = DATASET["transport"][transport_type]
    electricity_info = DATASET["electricity"]["grid_average"]

    travel_emissions = distance * transport_info["factor"]
    electricity_emissions = electricity_usage * electricity_info["factor"]
    total_daily = travel_emissions + electricity_emissions
    score = calculate_score(total_daily)
    scenario_totals = build_alternative_scenarios(distance, electricity_usage)
    clean_mode_total = min(item["daily_total"] for item in scenario_totals)
    reduction_gap = max(0, total_daily - clean_mode_total)

    return {
        "inputs": {
            "distance": distance,
            "transport_type": transport_type,
            "electricity_usage": electricity_usage,
        },
        "breakdown": {
            "travel": round(travel_emissions, 3),
            "electricity": round(electricity_emissions, 3),
            "total_daily": round(total_daily, 3),
            "total_monthly": round(total_daily * 30, 2),
            "total_yearly": round(total_daily * 365, 2),
            "travel_share": round((travel_emissions / total_daily) * 100, 1) if total_daily else 0,
            "electricity_share": round((electricity_emissions / total_daily) * 100, 1) if total_daily else 0,
        },
        "transport": transport_info,
        "classification": classify_footprint(total_daily),
        "score": score,
        "equivalencies": build_equivalencies(total_daily),
        "scenarios": scenario_totals,
        "reduction_gap": round(reduction_gap, 2),
        "suggestions": generate_suggestions(distance, transport_type, electricity_usage),
        "sources": DATASET["metadata"]["sources"],
    }


app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html", dataset=DATASET)


@app.post("/api/calculate")
def calculate():
    payload = request.get_json(silent=True) or request.form

    try:
        distance = float(payload.get("distance", 0))
        electricity_usage = float(payload.get("electricity_usage", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Distance and electricity usage must be numbers."}), 400

    transport_type = str(payload.get("transport_type", "")).lower()

    if distance < 0 or electricity_usage < 0:
        return jsonify({"error": "Inputs cannot be negative."}), 400

    if transport_type not in DATASET["transport"]:
        return jsonify({"error": "Please choose a valid transport type."}), 400

    return jsonify(calculate_result(distance, transport_type, electricity_usage))


if __name__ == "__main__":
    app.run(debug=True)
