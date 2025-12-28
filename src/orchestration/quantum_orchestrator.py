"""
Quantum Orchestrator - Parallel Task Runner
============================================
Runs validation tasks in parallel across multiple scenarios/locations.
Generic version that works with any configurable pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from multiprocessing import Pool, cpu_count
from typing import List, Tuple, Dict, Any, Callable, Optional
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


@dataclass
class Job:
    """A single job to execute."""
    name: str
    source: str
    params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class JobResult:
    """Result of a job execution."""
    job: Job
    success: bool
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class QuantumOrchestrator:
    """
    Parallel job orchestrator for signal validation pipelines.

    Can run jobs in parallel using multiprocessing or sequentially.
    """

    def __init__(
        self,
        max_workers: int = None,
        job_handler: Callable[[Job], JobResult] = None,
    ):
        """
        Initialize the orchestrator.

        Args:
            max_workers: Max parallel workers (default: cpu_count - 1)
            job_handler: Function to execute each job (receives Job, returns JobResult)
        """
        self.max_workers = max_workers or max(1, cpu_count() - 1)
        self.job_handler = job_handler or self._default_handler

    def _default_handler(self, job: Job) -> JobResult:
        """Default job handler - just logs the job."""
        logger.info(f"  Processing: {job.name}")
        return JobResult(job=job, success=True, result={"status": "processed"})

    def run_job(self, job: Job) -> JobResult:
        """Run a single job and return result."""
        try:
            return self.job_handler(job)
        except Exception as e:
            return JobResult(job=job, success=False, error=str(e))

    def run_sequential(self, jobs: List[Job]) -> Dict[str, Any]:
        """Run jobs sequentially (useful for debugging)."""
        logger.info(f"[Orchestrator] Running {len(jobs)} jobs sequentially")

        results = []
        successes = 0
        failures = 0

        for job in jobs:
            result = self.run_job(job)
            results.append(result)
            if result.success:
                logger.info(f"[OK] {job.name}")
                successes += 1
            else:
                logger.error(f"[FAIL] {job.name}: {result.error}")
                failures += 1

        return {
            "total": len(jobs),
            "successes": successes,
            "failures": failures,
            "results": [
                {
                    "name": r.job.name,
                    "success": r.success,
                    "result": r.result,
                    "error": r.error,
                }
                for r in results
            ],
        }

    def run_parallel(self, jobs: List[Job]) -> Dict[str, Any]:
        """Run jobs in parallel using multiprocessing."""
        logger.info(f"[Orchestrator] Running {len(jobs)} jobs with {self.max_workers} workers")

        results = []
        successes = 0
        failures = 0

        # Note: For Windows compatibility, ensure proper spawn method
        from multiprocessing import get_start_method, set_start_method
        try:
            if get_start_method(allow_none=True) is None:
                set_start_method("spawn")
        except RuntimeError:
            pass

        with Pool(processes=self.max_workers) as pool:
            for result in pool.imap_unordered(self.run_job, jobs):
                results.append(result)
                if result.success:
                    logger.info(f"[OK] {result.job.name}")
                    successes += 1
                else:
                    logger.error(f"[FAIL] {result.job.name}: {result.error}")
                    failures += 1

        return {
            "total": len(jobs),
            "successes": successes,
            "failures": failures,
            "results": [
                {
                    "name": r.job.name,
                    "success": r.success,
                    "result": r.result,
                    "error": r.error,
                }
                for r in results
            ],
        }

    def run(self, jobs: List[Job], parallel: bool = True) -> Dict[str, Any]:
        """
        Run jobs with chosen execution mode.

        Args:
            jobs: List of jobs to execute
            parallel: Use parallel execution (default: True)

        Returns:
            Summary dict with results
        """
        if parallel and len(jobs) > 1:
            return self.run_parallel(jobs)
        return self.run_sequential(jobs)


def create_validation_jobs(
    locations: List[str],
    data_sources: List[str],
) -> List[Job]:
    """
    Create validation jobs for each location/source combination.
    """
    jobs = []
    for location in locations:
        for source in data_sources:
            jobs.append(Job(
                name=f"{location}_{source}",
                source=source,
                params={"location": location},
            ))
    return jobs


def main() -> None:
    """CLI entrypoint for testing."""
    import argparse

    parser = argparse.ArgumentParser(description="Quantum Orchestrator")
    parser.add_argument(
        "--locations",
        nargs="+",
        default=["loc_001", "loc_002", "loc_003"],
        help="Locations to process",
    )
    parser.add_argument(
        "--sources",
        nargs="+",
        default=["primary", "secondary"],
        help="Data sources to process",
    )
    parser.add_argument(
        "--sequential",
        action="store_true",
        help="Run jobs sequentially instead of in parallel",
    )
    parser.add_argument(
        "--max-workers",
        type=int,
        default=None,
        help="Max parallel workers",
    )

    args = parser.parse_args()

    # Create jobs
    jobs = create_validation_jobs(args.locations, args.sources)

    # Run orchestrator
    orchestrator = QuantumOrchestrator(max_workers=args.max_workers)
    result = orchestrator.run(jobs, parallel=not args.sequential)

    print(f"\n[Summary]")
    print(f"  Total: {result['total']}")
    print(f"  Successes: {result['successes']}")
    print(f"  Failures: {result['failures']}")


if __name__ == "__main__":
    main()
