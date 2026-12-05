"""Named, random, direct and spectator requests share explicit match results."""

from pydantic import BaseModel, ConfigDict

from rock_paper_scissors.library.schemas import PolicyId


class RandomPolicyPool(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    pool: tuple[PolicyId, ...] = ()
