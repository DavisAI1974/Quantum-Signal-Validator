"""
Quantum Signal Validator - SaaS API
====================================
Validates predictive signal in time-series data.
Finds leading indicators that predict outcomes.

Endpoints:
- /validate - Run signal validation on data
- /analyze - Analyze validation outputs
- /orchestrate - Run parallel validation jobs
- /compress - Optimize data storage

Standalone product - no dependencies on other DavisAI services.
"""

from fastapi import FastAPI, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from pathlib import Path
import os
import json

app = FastAPI(
    title="Quantum Signal Validator",
    description="Find predictive signals in your data. Identify leading indicators that predict outcomes.",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# MODELS
# ============================================================================

class HealthResponse(BaseModel):
    status: str
    component: str
    version: str


class ValidationRequest(BaseModel):
    data_dir: str = "./data"
    output_dir: str = "./validation"
    locations: List[str] = ["loc_001", "loc_002", "loc_003"]
    outcomes: Optional[Dict[str, str]] = None
    data_sources: List[str] = ["primary"]


class ValidationResponse(BaseModel):
    success: bool
    status: str
    total_rows: int
    locations: List[str]
    leading_indicators: Optional[List[Dict[str, Any]]] = None
    strongest_signal: Optional[Dict[str, Any]] = None


class AnalyzeRequest(BaseModel):
    output_dir: str = "./validation"
    format: str = "json"  # json or markdown


class AnalyzeResponse(BaseModel):
    success: bool
    num_metrics: int
    num_strong_metrics: int
    top_metrics: List[Dict[str, Any]]
    summary: Optional[str] = None


class OrchestrationRequest(BaseModel):
    locations: List[str]
    sources: List[str] = ["primary"]
    parallel: bool = True
    max_workers: Optional[int] = None


class OrchestrationResponse(BaseModel):
    total: int
    successes: int
    failures: int
    results: List[Dict[str, Any]]


class CompressRequest(BaseModel):
    data: Dict[str, Any]


class CompressResponse(BaseModel):
    original_bytes: int
    compressed_bytes: int
    reduction_percent: float


# ============================================================================
# ENDPOINTS
# ============================================================================

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Check service health."""
    return HealthResponse(
        status="healthy",
        component="Quantum Signal Validator",
        version="1.0.0",
    )


@app.get("/info")
async def info():
    """Get service info and available endpoints."""
    return {
        "name": "Quantum Signal Validator",
        "description": "Find predictive signals in your data. Identify leading indicators that predict outcomes.",
        "version": "1.0.0",
        "category": "Analytics",
        "price": "$299/mo",
        "features": [
            "Multi-source data alignment",
            "Automatic correlation analysis",
            "Leading indicator discovery",
            "Case study comparisons",
            "Parallel processing for large datasets",
        ],
        "endpoints": [
            {"path": "/health", "method": "GET", "description": "Health check"},
            {"path": "/info", "method": "GET", "description": "Service info"},
            {"path": "/validate", "method": "POST", "description": "Run signal validation"},
            {"path": "/analyze", "method": "POST", "description": "Analyze validation results"},
            {"path": "/orchestrate", "method": "POST", "description": "Run parallel validation"},
            {"path": "/compress", "method": "POST", "description": "Optimize data storage"},
        ],
    }


@app.post("/validate", response_model=ValidationResponse)
async def validate(request: ValidationRequest):
    """
    Run signal validation on data.

    Finds leading indicators that correlate with outcomes.
    Returns the strongest signals and their correlation strength.
    """
    try:
        from src.validate_signal import ValidationConfig, run_validation

        config = ValidationConfig(
            data_dir=request.data_dir,
            output_dir=request.output_dir,
            sample_locations=request.locations,
            location_outcomes=request.outcomes or {},
            data_sources=request.data_sources,
        )

        result = run_validation(config, dry_run=False)

        # Get strongest signal
        strongest = None
        indicators = result.get("leading_indicators", [])
        if indicators:
            strongest = indicators[0]

        return ValidationResponse(
            success=result.get("status") == "success",
            status=result.get("status", "unknown"),
            total_rows=result.get("total_rows", 0),
            locations=result.get("locations", []),
            leading_indicators=indicators[:10],  # Top 10
            strongest_signal=strongest,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest):
    """
    Analyze validation outputs.

    Summarizes leading indicators and case study comparisons.
    """
    try:
        from src.analysis.quantum_copilot import QuantumCopilot

        copilot = QuantumCopilot()
        analysis = copilot.analyze_validation_outputs(
            Path(request.output_dir),
            use_nova=False,  # Standalone mode
        )

        return AnalyzeResponse(
            success=len(analysis.get("errors", [])) == 0,
            num_metrics=analysis.get("num_metrics", 0),
            num_strong_metrics=analysis.get("num_strong_metrics", 0),
            top_metrics=analysis.get("top_metrics", [])[:10],
            summary=analysis.get("markdown_summary") if request.format == "markdown" else None,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/orchestrate", response_model=OrchestrationResponse)
async def orchestrate(request: OrchestrationRequest):
    """
    Run parallel validation jobs across locations and sources.

    Scales to process thousands of locations efficiently.
    """
    try:
        from src.orchestration.quantum_orchestrator import (
            QuantumOrchestrator,
            create_validation_jobs,
        )

        jobs = create_validation_jobs(request.locations, request.sources)

        orchestrator = QuantumOrchestrator(max_workers=request.max_workers)
        result = orchestrator.run(jobs, parallel=request.parallel)

        return OrchestrationResponse(
            total=result["total"],
            successes=result["successes"],
            failures=result["failures"],
            results=result["results"],
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/compress", response_model=CompressResponse)
async def compress(request: CompressRequest):
    """
    Analyze data compression potential.

    Shows how much storage you can save with optimized formats.
    """
    original = json.dumps(request.data)
    original_bytes = len(original.encode('utf-8'))

    # Simple compression estimate (actual compression happens in Parquet)
    # Zstd typically achieves 50-80% reduction on JSON
    estimated_compressed = int(original_bytes * 0.35)

    reduction = (1 - estimated_compressed / original_bytes) * 100

    return CompressResponse(
        original_bytes=original_bytes,
        compressed_bytes=estimated_compressed,
        reduction_percent=round(reduction, 2),
    )


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8001))
    uvicorn.run(app, host="0.0.0.0", port=port)
