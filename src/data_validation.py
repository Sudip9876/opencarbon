try:
    from pydantic import BaseModel, Field, field_validator

    class Activity(BaseModel):
        activity: str
        quantity: float = Field(ge=0)
        unit: str
        month: str | None = None

        @field_validator("activity", "unit")
        @classmethod
        def nonempty(cls, value: str) -> str:
            if not value.strip():
                raise ValueError("must not be empty")
            return value
except ImportError:  # lets core calculators run in minimal Python environments
    class Activity:
        def __init__(self, **data):
            if float(data.get("quantity", -1)) < 0:
                raise ValueError("quantity must be non-negative")
            for field in ("activity", "unit"):
                if not str(data.get(field, "")).strip():
                    raise ValueError(f"{field} must not be empty")


def validate_activity_frame(frame):
    required = {"activity", "quantity", "unit"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    if frame.duplicated([c for c in ("month", "activity", "unit") if c in frame.columns]).any():
        raise ValueError("Duplicate activity records found")
    for row in frame.to_dict("records"):
        Activity(**row)
    return frame
