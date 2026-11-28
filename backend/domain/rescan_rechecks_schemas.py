from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


class OpenRecheck(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slot: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class RecoverRecheck(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class CollectRecheck(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    token: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
