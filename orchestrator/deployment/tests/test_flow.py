from types import SimpleNamespace

import pytest

import flow


# Stands in for Prefect's run_deployment, returning a run that did or did not complete
def fakeRun(completed):
    state = SimpleNamespace(is_completed=lambda: completed, name="Failed")
    return lambda name: SimpleNamespace(state=state)


# A successful step raises no error
def test_completed_run_passes(monkeypatch):
    monkeypatch.setattr(flow, "run_deployment", fakeRun(True))
    flow.run_and_check("x")


# A failed step raises an error, which stops the pipeline
def test_failed_run_raises(monkeypatch):
    monkeypatch.setattr(flow, "run_deployment", fakeRun(False))
    with pytest.raises(RuntimeError):
        flow.run_and_check("x")


# The order is ingest, labeling, features, training
def test_pipeline_runs_steps_in_order(monkeypatch):
    steps = []
    monkeypatch.setattr(flow, "run_and_check", steps.append)
    flow.weekly_pipeline.fn()  # the plain function, without a Prefect server
    assert [step.split("-")[0] for step in steps] == ["ingest", "labeling", "features", "training"]
