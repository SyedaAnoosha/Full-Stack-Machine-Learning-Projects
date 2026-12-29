from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

YesNo = Literal[0, 1]


class PCOSPredictionRequest(BaseModel):
    # An old form that still sends removed questions gets a clear error, not a quiet guess.
    model_config = ConfigDict(extra="forbid")

    age: float = Field(ge=18, le=50)  # the people in the data are 20 to 48
    cycle_irregular: YesNo
    weight_gain: YesNo
    hair_growth: YesNo
    skin_darkening: YesNo
    pimples: YesNo

    # From an ultrasound report. Send both or neither.
    follicles_left: Optional[int] = Field(None, ge=0, le=40)
    follicles_right: Optional[int] = Field(None, ge=0, le=40)

    @model_validator(mode="after")
    def both_ovaries_or_neither(self):
        if (self.follicles_left is None) != (self.follicles_right is None):
            raise ValueError("Send follicle counts for both ovaries, or for neither.")
        return self

    @property
    def has_scan(self) -> bool:
        return self.follicles_left is not None


class PakistanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cycle_irregular: YesNo
    hair_growth: YesNo
    family_pcos: YesNo
    bmi: float = Field(ge=12, le=60)


class Factor(BaseModel):
    name: str
    effect: float  # how far the score falls if only this answer becomes a typical one


class Group(BaseModel):
    """People in the dataset whose score was between `from` and `to`."""

    from_: int = Field(alias="from")
    to: int
    pcos: int
    no_pcos: int


class PCOSPrediction(BaseModel):
    prediction: YesNo  # 1 = the score reached the cut-off
    score: float = Field(ge=0, le=1)  # the model's score, not a personal chance of PCOS
    threshold: float
    model: Literal["answers", "scan", "pakistan"]
    factors: list[Factor]
    similar: Group
