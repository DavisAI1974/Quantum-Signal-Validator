"""
Quantum Validator - Multi-Scenario Validation Runner
=====================================================
Runs validate_signal across multiple scenarios (different location sets)
and aggregates the results with NOVA optimization for LLM output.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional

from ..validate_signal import ValidationConfig, run_validation


@dataclass
class ValidationScenario:
    """A single validation scenario configuration."""
    name: str
    data_dir: Path
    output_dir: Path
    sample_locations: List[str] = field(default_factory=list)
    location_outcomes: Dict[str, str] = field(default_factory=dict)


class QuantumValidator:
    """
    Runs validation across multiple scenarios and aggregates results.
    """

    def __init__(
        self,
        base_data_dir: Path = None,
        base_output_dir: Path = None,
    ):
        self.base_data_dir = Path(base_data_dir or "./data")
        self.base_output_dir = Path(base_output_dir or "./validation")
        self.scenarios: List[ValidationScenario] = []

    def add_scenario(self, scenario: ValidationScenario) -> None:
        """Add a validation scenario."""
        self.scenarios.append(scenario)

    def add_scenario_from_dict(self, config: Dict[str, Any]) -> None:
        """Add a scenario from a dictionary config."""
        scenario = ValidationScenario(
            name=config.get("name", "unnamed"),
            data_dir=Path(config.get("data_dir", self.base_data_dir)),
            output_dir=Path(config.get("output_dir", self.base_output_dir / config.get("name", "unnamed"))),
            sample_locations=config.get("sample_locations", []),
            location_outcomes=config.get("location_outcomes", {}),
        )
        self.scenarios.append(scenario)

    def run_scenario(self, scenario: ValidationScenario) -> Tuple[str, Dict]:
        """Run a single validation scenario and return its name + result dict."""
        cfg = ValidationConfig(
            data_dir=str(scenario.data_dir),
            output_dir=str(scenario.output_dir),
            sample_locations=scenario.sample_locations,
            location_outcomes=scenario.location_outcomes,
        )
        result = run_validation(cfg, dry_run=False)
        return scenario.name, result or {}

    def run_all(self) -> Dict[str, Dict]:
        """
        Run all configured scenarios sequentially.
        Returns mapping: scenario_name -> result dict from run_validation.
        """
        results: Dict[str, Dict] = {}
        for scenario in self.scenarios:
            print(f"\n[Quantum Validator] Running scenario: {scenario.name}")
            name, res = self.run_scenario(scenario)
            results[name] = res
        return results

    def get_summary(self, results: Dict[str, Dict]) -> Dict[str, Any]:
        """Generate a summary of all scenario results."""
        summary = {
            "total_scenarios": len(results),
            "successful_scenarios": sum(1 for r in results.values() if r.get("status") == "success"),
            "total_rows_processed": sum(r.get("total_rows", 0) for r in results.values()),
            "scenarios": {},
        }

        for name, result in results.items():
            summary["scenarios"][name] = {
                "status": result.get("status"),
                "rows": result.get("total_rows", 0),
                "locations": result.get("locations", []),
            }

        return summary


def main() -> None:
    """CLI entrypoint: python -m src.validation.quantum_validator"""
    import argparse

    parser = argparse.ArgumentParser(description="Quantum Validator - Multi-Scenario Validation")
    parser.add_argument(
        "--data-dir",
        default="./data",
        help="Base data directory",
    )
    parser.add_argument(
        "--output-dir",
        default="./validation",
        help="Base output directory",
    )
    parser.add_argument(
        "--locations",
        nargs="+",
        default=["loc_001", "loc_002", "loc_003"],
        help="Sample locations to validate",
    )

    args = parser.parse_args()

    validator = QuantumValidator(
        base_data_dir=Path(args.data_dir),
        base_output_dir=Path(args.output_dir),
    )

    # Add default scenario
    validator.add_scenario(ValidationScenario(
        name="default",
        data_dir=Path(args.data_dir),
        output_dir=Path(args.output_dir) / "default",
        sample_locations=args.locations,
    ))

    results = validator.run_all()
    summary = validator.get_summary(results)

    print("\n[Quantum Validator] Completed scenarios:")
    for name, info in summary["scenarios"].items():
        print(f"  - {name}: {info['status']} ({info['rows']} rows)")


if __name__ == "__main__":
    main()
