# Carbon Footprint Studio

A polished Python web app that calculates a user's carbon footprint from:

- Daily travel distance
- Transport type (`car`, `bus`, `bike`)
- Daily electricity usage

## Features

- Attractive, responsive website UI
- Flask backend with JSON API
- India-reference dataset stored locally in `data/emission_factors.json`
- Daily, monthly, and yearly emissions breakdown
- Smart eco-friendly recommendations based on the user's inputs

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:5000`

## Dataset notes

The project now uses India-specific references for:

- Grid electricity: `0.71600 kgCO2e / kWh`
  Source: Central Electricity Authority (CEA) CO2 Baseline Database Version 21.0.
- Petrol car: `0.15300 kgCO2e / km`
  Source basis: India GHG Program road transport factors. This app uses a representative India petrol-car estimate for a simple consumer calculator.
- Intracity bus: `0.01516 kgCO2e / passenger-km`
  Source: India GHG Program road transport factors.

Bicycle travel is treated as `0.0 kgCO2e / km` for operational travel emissions in this app.
