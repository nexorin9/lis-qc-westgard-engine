# LIS-QC-Westgard-Engine

LIS Laboratory Quality Control Westgard Rules Unattended Interpretation Engine — Models Westgard rules as a deterministic rule engine, automatically determines whether QC batches are valid/out-of-control, and generates interpretation records for review. Out-of-control items trigger tiered alerts, with optional LLM-assisted generation of out-of-control analysis narratives (disabled by default).

## Project Background

In the daily quality control of laboratory departments, Westgard rules are the core standard for determining whether measurement results are in control. Traditional methods rely on manual line-by-line verification, which is prone to missed or erroneous judgments. This project implements Westgard rules as a deterministic rule engine, supporting:

- Multi-rule combined interpretation (12s, 13s, 22s, R4s, 41s, 10x)
- Tiered out-of-control alerts (INFO / WARNING / CRITICAL)
- Levey-Jennings control chart and EWMA control chart visualization
- CLI and FastAPI dual interfaces
- Optional LLM out-of-control analysis narratives (requires API key, disabled by default, still works without external dependencies)

## Core Modules

- `src/data/` — QC data models, CSV/Excel parsers, simulation data generators
- `src/rules/` — Westgard rule definitions and implementations for each rule (12s/13s/22s/R4s/41s/10x)
- `src/rules/engine.py` — Rule engine aggregator, multi-rule combined interpretation
- `src/charts/` — Levey-Jennings control chart, EWMA control chart, multi-rule visualization panel
- `src/alerts/` — Tiered alert routing (CLI color output / Webhook)
- `src/llm/` — Optional LLM out-of-control analysis narratives (requires API key, disabled by default)
- `src/main.py` — CLI entry point
- `api/main.py` — FastAPI service

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### CLI Batch Interpretation

```bash
# Read CSV format QC data and output interpretation results
python src/main.py --input data/正常在控示例.csv --format csv

# Read Excel format QC data and output JSON report
python src/main.py --input data/失控案例集.xlsx --format xlsx --output-json result.json

# Specify a subset of interpretation rules
python src/main.py --input data/样本.csv --format csv --rules 12s,13s,R4s
```

### FastAPI Service

```bash
# Start the service
uvicorn api.main:app --host 0.0.0.0 --port 8000

# Batch interpretation
curl -X POST http://localhost:8000/qc/evaluate-batch \
  -H "Content-Type: application/json" \
  -d '{"batches":[{"batch_id":"B001","level":"L1","measurements":[100,102,98,101,99]}]}'
```

## Directory Structure

```
lis-qc-westgard-engine/
├── buymeacoffee.png        # Donation QR code
├── .gitignore
├── requirements.txt
├── README.md
├── src/
│   ├── __init__.py
│   ├── main.py             # CLI entry point
│   ├── data/
│   │   ├── __init__.py
│   │   ├── models.py       # QC data models
│   │   ├── parser.py       # CSV/Excel parser
│   │   └── simulator.py    # Simulation data generator
│   ├── rules/
│   │   ├── __init__.py
│   │   ├── definitions.py  # Westgard rule metadata
│   │   ├── engine.py       # Rule engine aggregator
│   │   ├── rule_12s.py
│   │   ├── rule_13s.py
│   │   ├── rule_22s.py
│   │   ├── rule_r4s.py
│   │   ├── rule_41s.py
│   │   └── rule_10x.py
│   ├── charts/
│   │   ├── __init__.py
│   │   ├── ewma.py         # EWMA control chart
│   │   ├── lj.py           # Levey-Jennings control chart
│   │   └── multi_rule.py   # Multi-rule visualization panel
│   ├── alerts/
│   │   ├── __init__.py
│   │   └── router.py       # Tiered alert routing
│   └── llm/
│       ├── __init__.py
│       └── explainer.py    # Optional LLM out-of-control analysis
└── api/
    ├── __init__.py
    ├── main.py             # FastAPI service
    └── schemas.py          # API data models
```

## Westgard Rules Reference

| Rule | Description | Out-of-Control Type |
|------|-------------|---------------------|
| 12s | A single measurement exceeds ±2SD from mean | Warning |
| 13s | Three consecutive measurements exceed ±3SD from mean | Out of Control |
| 22s | Two consecutive >+2SD and two other <-2SD | Out of Control |
| R4s | Two consecutive measurements differ by >4SD | Out of Control |
| 41s | Four consecutive >+1SD or four consecutive <-1SD | Out of Control |
| 10x | Ten consecutive measurements on the same side of the mean | Out of Control |

## Configuration

The LLM narrative feature requires setting an environment variable:

```bash
# .env file (optional, does not affect core interpretation functionality)
OPENAI_API_KEY=sk-xxxxx
```

If no API key is set, the system outputs a structured fallback narrative containing the out-of-control rules, measurement values, and recommended actions.

## Output Example

Interpretation result JSON structure:

```json
{
  "batch_id": "B001",
  "overall_status": "OUT_OF_CONTROL",
  "violations": [
    {
      "rule": "12s",
      "severity": "WARNING",
      "positions": [3],
      "values": [2.3],
      "explanation": "The 3rd measurement deviates from the mean by +2.3SD, triggering the 12s warning rule"
    }
  ],
  "ewma_chart": "base64...",
  "lj_chart": "base64..."
}
```
