"""Validate inference contracts independently of live services."""

from uuid import UUID

import pytest
from pydantic import ValidationError

from sentinel.schema.v2 import (
    ClassificationResult,
    InferenceEventV2,
    RegressionResult,
)


def event_payload(result: dict[str, object]) -> dict[str, object]:
    return {
        "schema_version": "v2",
        "inference_id": UUID("12345678-1234-5678-1234-567812345678"),
        "sample_id": "sample-123",
        "timestamp": 1_700_000_000.0,
        "model_id": "example-model",
        "model_version": "v1",
        "result": result,
    }


@pytest.mark.parametrize("label", [7, 42, "cat"])
def test_classification(label: int | str) -> None:
    event = InferenceEventV2.model_validate(event_payload({
        "task_type": "classification", "predicted_class": label,
    }))
    assert isinstance(event.result, ClassificationResult)
    assert event.result.predicted_class == label
    assert event.result.confidence is None


@pytest.mark.parametrize("value", [5.5, -2.5, 0.0])
def test_regression(value: float) -> None:
    event = InferenceEventV2.model_validate(event_payload({
        "task_type": "regression", "value": value,
    }))
    assert isinstance(event.result, RegressionResult)
    assert event.result.value == value
    assert InferenceEventV2.model_validate_json(event.model_dump_json()) == event


@pytest.mark.parametrize("result", [
    {"task_type": "regression", "value": float("nan")},
    {"task_type": "regression", "value": float("inf")},
    {"task_type": "regression", "value": "5.5"},
    {"task_type": "regression", "value": True},
    {"task_type": "classification", "predicted_class": True},
    {"task_type": "classification", "predicted_class": ""},
    {"task_type": "classification", "predicted_class": 7, "confidence": 1.1},
    {"task_type": "regression", "predicted_class": 7},
    {"task_type": "regression", "value": 5.5, "confidence": 0.9},
    {"task_type": "unknown", "value": 5.5},
])
def test_invalid_result(result: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        InferenceEventV2.model_validate(event_payload(result))


def test_invalid_schema_version() -> None:
    payload = event_payload({"task_type": "regression", "value": 5.5})
    payload["schema_version"] = "v1"
    with pytest.raises(ValidationError):
        InferenceEventV2.model_validate(payload)
