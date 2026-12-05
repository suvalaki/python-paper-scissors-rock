"""Named, random, direct and spectator requests share explicit match results."""

from pydantic import BaseModel, ConfigDict

from rock_paper_scissors.library.schemas import PolicyId


class NamedPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    policy: PolicyId
