"""
Quantum Signal Validator - Core Signal Validation
==================================================
Validates that predictive signal exists in time-series data.
Standalone SaaS version with configurable data sources.

This module:
1. Aligns data sources by location and time
2. Calculates transformation metrics
3. Compares case studies to find leading indicators
4. Does NOT tell the model what to look for - just validates signal exists
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


@dataclass
class ValidationConfig:
    """Configuration for signal validation."""
    data_dir: str = './data'
    output_dir: str = './validation'

    # Sample locations (ZIPs, regions, etc.)
    sample_locations: List[str] = field(default_factory=list)

    # Known outcomes for validation
    location_outcomes: Dict[str, str] = field(default_factory=dict)

    # Data source configuration
    data_sources: List[str] = field(default_factory=lambda: ['primary'])

    def __post_init__(self):
        if not self.sample_locations:
            self.sample_locations = ['loc_001', 'loc_002', 'loc_003']

        if not self.location_outcomes:
            self.location_outcomes = {
                'loc_001': 'TRANSFORMED',
                'loc_002': 'TRANSFORMING',
                'loc_003': 'STABLE',
            }

        Path(self.output_dir).mkdir(parents=True, exist_ok=True)


class DataAligner:
    """
    Aligns multiple data sources by location and time period.
    No feature selection - keeps ALL variables.
    """

    def __init__(self, config: ValidationConfig):
        self.config = config
        self.data_dir = Path(config.data_dir)

    def load_parquet_source(self, source_name: str) -> pd.DataFrame:
        """Load and process a Parquet data source."""
        source_dir = self.data_dir / source_name
        all_data = []

        if not source_dir.exists():
            logger.warning(f"Source directory not found: {source_dir}")
            return pd.DataFrame()

        for f in source_dir.glob('*.parquet'):
            df = pd.read_parquet(f)
            metric_name = f.stem

            # Find date columns (format: YYYY-MM-DD or similar)
            date_cols = [c for c in df.columns if str(c)[:4].isdigit()]
            id_cols = [c for c in df.columns if c not in date_cols]

            if not date_cols:
                # No date columns - treat as static data
                all_data.append(df)
                continue

            # Melt wide to long format
            df_long = df.melt(
                id_vars=id_cols,
                value_vars=date_cols,
                var_name='date',
                value_name=metric_name
            )

            # Extract location identifier
            location_cols = ['location', 'zip', 'region', 'RegionName', 'id']
            for col in location_cols:
                if col in df_long.columns:
                    df_long['location'] = df_long[col].astype(str)
                    break

            # Parse date to year-month
            if 'date' in df_long.columns:
                df_long['date'] = pd.to_datetime(df_long['date'], errors='coerce')
                df_long['year'] = df_long['date'].dt.year
                df_long['month'] = df_long['date'].dt.month

            keep_cols = ['location', 'year', 'month', metric_name]
            keep_cols = [c for c in keep_cols if c in df_long.columns]
            all_data.append(df_long[keep_cols])

        if not all_data:
            return pd.DataFrame()

        # Merge all metrics
        result = all_data[0]
        for df in all_data[1:]:
            merge_cols = [c for c in ['location', 'year', 'month'] if c in df.columns and c in result.columns]
            if merge_cols:
                result = result.merge(df, on=merge_cols, how='outer')
            else:
                result = pd.concat([result, df], ignore_index=True)

        return result

    def load_csv_source(self, source_name: str) -> pd.DataFrame:
        """Load CSV data source."""
        source_dir = self.data_dir / source_name
        all_data = []

        if not source_dir.exists():
            return pd.DataFrame()

        for f in source_dir.glob('*.csv'):
            df = pd.read_csv(f)
            all_data.append(df)

        if not all_data:
            return pd.DataFrame()

        return pd.concat(all_data, ignore_index=True)

    def align_all(self) -> pd.DataFrame:
        """Align all configured data sources."""
        logger.info("Loading data sources...")

        all_sources = []
        for source in self.config.data_sources:
            # Try Parquet first, then CSV
            df = self.load_parquet_source(source)
            if df.empty:
                df = self.load_csv_source(source)

            if not df.empty:
                logger.info(f"  {source}: {len(df)} rows, {len(df.columns)} cols")
                all_sources.append(df)
            else:
                logger.warning(f"  {source}: no data found")

        if not all_sources:
            logger.error("No data sources loaded")
            return pd.DataFrame()

        # Start with first source as base
        aligned = all_sources[0]

        # Merge additional sources
        for df in all_sources[1:]:
            merge_cols = [c for c in ['location', 'year', 'month'] if c in df.columns and c in aligned.columns]
            if merge_cols:
                aligned = aligned.merge(df, on=merge_cols, how='outer')

        logger.info(f"\nAligned dataset: {len(aligned)} rows, {len(aligned.columns)} columns")
        return aligned


def calculate_leading_indicators(aligned: pd.DataFrame, target_col: str = None) -> pd.DataFrame:
    """
    Calculate correlation of all metrics with the target variable.
    Returns metrics sorted by absolute correlation.
    """
    if aligned.empty:
        return pd.DataFrame()

    numeric_cols = aligned.select_dtypes(include=[np.number]).columns.tolist()

    # If no target specified, use first numeric column with 'value' or 'price' in name
    if target_col is None:
        for col in numeric_cols:
            if 'value' in col.lower() or 'price' in col.lower():
                target_col = col
                break
        if target_col is None and numeric_cols:
            target_col = numeric_cols[0]

    if target_col not in aligned.columns:
        logger.warning(f"Target column '{target_col}' not found")
        return pd.DataFrame()

    correlations = []
    for col in numeric_cols:
        if col == target_col:
            continue

        # Calculate correlation
        valid = aligned[[col, target_col]].dropna()
        if len(valid) > 10:
            corr = valid[col].corr(valid[target_col])
            correlations.append({
                'metric': col,
                'correlation': corr,
                'abs_correlation': abs(corr),
                'sample_size': len(valid),
            })

    if not correlations:
        return pd.DataFrame()

    result = pd.DataFrame(correlations)
    result = result.sort_values('abs_correlation', ascending=False)

    return result


def run_validation(config: ValidationConfig, dry_run: bool = False) -> Dict[str, Any]:
    """
    Run signal validation on configured data sources.

    Args:
        config: ValidationConfig with data paths and locations.
        dry_run: If True, only logs what would be done.

    Returns:
        Dict with validation results.
    """
    logger.info("=" * 60)
    logger.info("Quantum Signal Validation")
    logger.info("=" * 60)

    if dry_run:
        logger.info("[DRY RUN] Would validate locations: %s", config.sample_locations)
        return {"status": "dry_run", "locations": config.sample_locations}

    # Align data
    aligner = DataAligner(config)
    aligned = aligner.align_all()

    if aligned.empty:
        logger.error("No aligned data - validation cannot proceed")
        return {"status": "error", "message": "No aligned data"}

    # Filter to sample locations if location column exists
    if 'location' in aligned.columns:
        aligned = aligned[aligned['location'].isin(config.sample_locations)]
        logger.info(f"\nFiltered to sample locations: {len(aligned)} rows")

    results: Dict[str, Any] = {
        "status": "success",
        "total_rows": len(aligned),
        "locations": config.sample_locations,
        "outcomes": config.location_outcomes,
        "columns": list(aligned.columns),
    }

    # Calculate stats per location
    location_stats = {}
    if 'location' in aligned.columns:
        for loc in config.sample_locations:
            loc_data = aligned[aligned['location'] == loc]
            if loc_data.empty:
                location_stats[loc] = {"rows": 0, "outcome": config.location_outcomes.get(loc)}
                continue

            numeric_cols = loc_data.select_dtypes(include=[np.number]).columns.tolist()
            stats = {}
            for col in numeric_cols:
                col_data = loc_data[col].dropna()
                if len(col_data) > 0:
                    stats[col] = {
                        "count": len(col_data),
                        "mean": float(col_data.mean()),
                        "min": float(col_data.min()),
                        "max": float(col_data.max()),
                    }

            location_stats[loc] = {
                "rows": len(loc_data),
                "outcome": config.location_outcomes.get(loc),
                "stats": stats,
            }

    results["location_stats"] = location_stats

    # Calculate leading indicators
    indicators = calculate_leading_indicators(aligned)
    if not indicators.empty:
        results["leading_indicators"] = indicators.head(20).to_dict('records')

        # Save indicators
        indicators_path = Path(config.output_dir) / "leading_indicators.csv"
        indicators.to_csv(indicators_path, index=False)
        logger.info(f"Saved leading indicators to: {indicators_path}")

    # Log summary
    logger.info("\n" + "=" * 60)
    logger.info("Validation Summary")
    logger.info("=" * 60)
    for loc, stat in location_stats.items():
        outcome = stat.get("outcome", "UNKNOWN")
        rows = stat.get("rows", 0)
        logger.info(f"  {loc} ({outcome}): {rows} rows")

    # Save aligned data
    output_path = Path(config.output_dir) / "aligned_data.parquet"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    aligned.to_parquet(output_path, index=False)
    logger.info(f"\nSaved aligned data to: {output_path}")

    return results


if __name__ == "__main__":
    config = ValidationConfig(
        data_dir="./data",
        output_dir="./validation",
    )
    run_validation(config)
