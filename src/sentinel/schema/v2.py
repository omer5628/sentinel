"""Version 2 inference result contracts for supported task types."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat


class ContractModel(BaseModel):
    """Apply common validation rules to all contracts."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class ClassificationResult(ContractModel):
    """Represent a discrete class and optional confidence."""

    task_type: Literal["classification"]
    predicted_class: int | Annotated[str, Field(min_length=1)]
    confidence: Annotated[FiniteFloat, Field(ge=0, le=1)] | None = None


class RegressionResult(ContractModel):
    """Represent a finite scalar regression prediction."""

    task_type: Literal["regression"]
    value: FiniteFloat


PredictionResult = Annotated[
    ClassificationResult | RegressionResult,
    Field(discriminator="task_type"),
]


class InferenceEventV2(ContractModel):
    """Store task-independent metadata and a typed prediction result."""

    schema_version: Literal["v2"]
    inference_id: UUID
    sample_id: str = Field(min_length=1, max_length=200)
    timestamp: FiniteFloat = Field(gt=0)
    model_id: str = Field(min_length=1, max_length=128)
    model_version: str = Field(min_length=1, max_length=128)
    result: PredictionResult
