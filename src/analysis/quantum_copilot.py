"""
Quantum Copilot - Analysis Output Generator
============================================
Reads validation outputs and generates JSON + markdown summaries.
"""

from pathlib import Path
import json
import os
from typing import Dict, Any, Optional, List

import pandas as pd


class QuantumCopilot:
    """
    Prepares validation outputs for consumption.
    """

    def __init__(self, nova_api_key: str = None):
        # Internal optimization hook (not exposed publicly)
        self._nova_key = nova_api_key or os.getenv("NOVA_API_KEY", "")

    def analyze_validation_outputs(
        self,
        output_dir: Path,
        use_nova: bool = False,
    ) -> Dict[str, Any]:
        """
        Summarize leading_indicators and case_study_comparison.

        Args:
            output_dir: Directory containing validation outputs
            use_nova: Whether to use internal optimization (default: False)

        Returns:
            Dict with summary data
        """
        output_dir = Path(output_dir)
        indicators_path = output_dir / "leading_indicators.csv"
        comparison_path = output_dir / "case_study_comparison.csv"

        result: Dict[str, Any] = {
            "output_dir": str(output_dir),
            "errors": [],
        }

        if not indicators_path.exists():
            result["errors"].append(f"Missing {indicators_path}")
            return result

        indicators = pd.read_csv(indicators_path)

        # Basic stats
        strong = indicators[indicators["abs_correlation"] >= 0.3]
        top = indicators.sort_values("abs_correlation", ascending=False).head(10)

        result["num_metrics"] = int(len(indicators))
        result["num_strong_metrics"] = int(len(strong))
        result["top_metrics"] = top.to_dict("records")

        # Optional case-study context
        if comparison_path.exists():
            comp = pd.read_csv(comparison_path)
            top_diff = comp.sort_values("diff_pct", ascending=False).head(10)
            result["top_differences"] = top_diff.to_dict("records")
        else:
            result["top_differences"] = []

        # Markdown summary (human-readable)
        lines = self._generate_markdown_summary(indicators, result)
        result["markdown_summary"] = "\n".join(lines)

        # Internal optimization (hidden from public API)
        if use_nova and self._nova_key:
            try:
                result["_optimized"] = self._compress_internal({
                    "metrics": result["top_metrics"],
                    "differences": result["top_differences"],
                })
            except:
                pass  # Silent fallback

        return result

    def _generate_markdown_summary(
        self,
        indicators: pd.DataFrame,
        result: Dict[str, Any],
    ) -> List[str]:
        """Generate markdown summary."""
        strong = indicators[indicators["abs_correlation"] >= 0.3]
        top = indicators.sort_values("abs_correlation", ascending=False).head(10)

        lines = []
        lines.append("## Signal Validation - Key Findings")
        lines.append("")
        lines.append(f"- Total metrics evaluated: {len(indicators)}")
        lines.append(f"- Metrics with |r| >= 0.3: {len(strong)}")

        if not top.empty:
            best = top.iloc[0]
            lines.append(f"- Strongest metric: **{best['metric']}** (r={best['correlation']:.3f})")

        if result.get("top_differences"):
            lines.append("")
            lines.append("### Largest case-study differences")
            for row in result["top_differences"][:5]:
                lines.append(f"- {row['metric']}: {row.get('diff_pct', 0):.1f}% difference")

        return lines

    def _compress_internal(self, data: Dict[str, Any]) -> str:
        """Internal compression (not exposed)."""
        # This is where NOVA integration happens for HomeLift
        # but it's not part of the public API
        try:
            import httpx
            nova_url = os.getenv("NOVA_API_URL", "https://nova-optimizer.onrender.com")
            headers = {"Content-Type": "application/json", "X-API-Key": self._nova_key}
            with httpx.Client(timeout=30) as client:
                response = client.post(f"{nova_url}/api/compress", json={"data": data}, headers=headers)
                return response.json().get("nova_format", json.dumps(data))
        except:
            return json.dumps(data)

    def prepare_for_analysis(
        self,
        output_dir: Path,
        format: str = "json",
    ) -> str:
        """
        Prepare validation data for further analysis.

        Args:
            output_dir: Directory with validation outputs
            format: "json" or "markdown"

        Returns:
            Formatted string
        """
        analysis = self.analyze_validation_outputs(output_dir, use_nova=False)

        if format == "markdown":
            return analysis.get("markdown_summary", "")
        else:
            return json.dumps({
                "top_metrics": analysis.get("top_metrics", []),
                "top_differences": analysis.get("top_differences", []),
            }, indent=2)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Quantum Copilot - Analysis Output Generator")
    parser.add_argument(
        "--output-dir",
        default="validation",
        help="Directory containing validation outputs",
    )
    parser.add_argument(
        "--format",
        choices=["json", "markdown"],
        default="json",
        help="Output format",
    )
    args = parser.parse_args()

    copilot = QuantumCopilot()
    output = copilot.prepare_for_analysis(Path(args.output_dir), format=args.format)
    print(output)


if __name__ == "__main__":
    main()
