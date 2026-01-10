# Quantum Signal Validator

**Find predictive signals in your data. Identify leading indicators that predict outcomes.**

## What It Does

Quantum Signal Validator analyzes time-series data to find metrics that predict future outcomes. It's like having a data scientist find the needles in your haystack automatically.

### Key Features

- **Multi-source data alignment** - Combine data from different sources by location and time
- **Automatic correlation analysis** - Find which metrics correlate with outcomes
- **Leading indicator discovery** - Identify signals that appear before outcomes
- **Case study comparisons** - Compare different locations to find patterns
- **Parallel processing** - Scale to thousands of locations efficiently

## Use Cases

- **Real Estate**: Find signals that predict neighborhood transformation
- **Finance**: Discover leading indicators for market movements
- **Healthcare**: Identify early warning signs in patient data
- **Retail**: Predict store performance from external signals

## Quick Start

```bash
# Install
pip install -r requirements.txt

# Run the API
python main.py

# Or use uvicorn
uvicorn main:app --host 0.0.0.0 --port 8001
```

## API Endpoints

### POST /validate
Run signal validation on your data.

```json
{
  "data_dir": "./data",
  "output_dir": "./validation",
  "locations": ["loc_001", "loc_002"],
  "outcomes": {"loc_001": "GOOD", "loc_002": "BAD"},
  "data_sources": ["primary"]
}
```

### POST /analyze
Analyze validation results and get insights.

```json
{
  "output_dir": "./validation",
  "format": "json"
}
```

### POST /orchestrate
Run parallel validation across many locations.

```json
{
  "locations": ["loc_001", "loc_002", "loc_003"],
  "sources": ["primary", "secondary"],
  "parallel": true,
  "max_workers": 4
}
```

## Data Format

Place your data in Parquet or CSV files:

```
data/
  primary/
    metrics_2020.parquet
    metrics_2021.parquet
  secondary/
    other_data.csv
```

Files should have:
- A location column (zip, region, id, etc.)
- Date columns or year/month columns
- Numeric metrics to analyze

## Output

The validator produces:
- `leading_indicators.csv` - Metrics ranked by correlation strength
- `aligned_data.parquet` - Combined dataset for further analysis

## Pricing

$299/month - Includes API access and support.

## Support

Contact: davisgreg714@gmail.com
