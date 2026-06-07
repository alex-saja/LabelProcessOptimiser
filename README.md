# LPO - Label Processing Optimizer

A **real production-grade optimization algorithm** built for and inspired by an industrial labeling firm.

Every constraint in this model — from coil dimensions to nested margin hierarchies — comes from actual physical label printing workflows. The CP-SAT solver computes optimal sheet layouts that minimize material waste, solving in seconds what used to take experienced operators hours of manual trial and error.

## The optimization model

At the core is a **CP-SAT constraint programming model** (Google OR-Tools) that simultaneously solves:

- **Label orientation** — horizontal or vertical placement on the coil
- **Strip partitioning** — how many strips and how many sheets per strip
- **Sheet geometry** — optimal sheet width/height within configurable bounds
- **Label grid** — rows × columns per sheet, minimizing unused space
- **Margin hierarchy** — three nested levels (coil-to-sheet, sheet-to-label, inter-label), each with independent left/right/top/bottom/middle values, exactly as in real production

The solver iterates over orientation and divisor configurations, returning the layout with the **lowest total material usage**.

## Key features

- **Real-world origin** — constraints, margin structure, and parameters directly modeled from industrial label production
- **Integer programming** with Google CP-SAT for exact optimal solutions
- **Configurable constraints**: coil dimensions, sheet min/max, margins at every level
- **Visual output**: matplotlib-generated plan diagram with strips, sheets, and labels
- **Streamlit UI** for interactive parameter adjustment and PDF export
- **YAML-based configuration** for easy parameter tuning without code changes

## How to run

### Prerequisites

- Python 3.9
- [Poetry](https://python-poetry.org/docs/)

### Setup

```bash
poetry install
```

### Run the Streamlit app

```bash
poetry run streamlit run lpo/app/production_plan.py
```

Interactive UI for adjusting parameters, computing layouts, and exporting PDF plans.

### Run as a script

```bash
poetry run python -c "
from lpo.lpo_be.optimiser import find_best_plan
from lpo.lpo_be.classes import Order
import yaml, box

with open('config/printing_parameters.yml') as f:
    cfg = box.Box(yaml.safe_load(f))

order = Order(n_labels=1000, label_width=70, label_length=30)
plan, output = find_best_plan(order, cfg)
print(output)
"
```

## Project structure

```
lpo/
├── app/                    # Streamlit web application
│   ├── production_plan.py  # Main entry point
│   └── pages/
│       ├── about.py        # About page
│       └── user_profile.py # User profile
└── lpo_be/                 # Core optimization engine
    ├── optimiser.py        # CP-SAT optimization model
    ├── plotter.py          # Plan visualization
    └── classes.py          # Data models
config/
    └── printing_parameters.yml  # Default constraints
```

## Configuration

All physical constraints are defined in `config/printing_parameters.yml`:

| Parameter | Description |
|-----------|-------------|
| `MAX_COIL_HEIGHT` / `MAX_COIL_EXTENSION` | Coil dimensions |
| `MIN/MAX_SHEET_WIDTH` / `MIN/MAX_SHEET_HEIGHT` | Sheet size bounds |
| `CSH_LEFT/RIGHT` | Coil-to-sheet horizontal margins |
| `CSV_TOP/MID/BOTTOM` | Coil-to-sheet vertical margins |
| `SLH_LEFT/MID/RIGHT` | Sheet-to-label horizontal margins |
| `SLV_TOP/MID/BOTTOM` | Sheet-to-label vertical margins |
| `DIVISORS` | Allowed label count divisors |
| `SHEETS_PER_STRIP` | Allowed sheets per strip values |
| `UNIFORM_STRIPS` | Whether all strips must be equal width |
