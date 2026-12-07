from typing import List, Literal, Optional

from pydantic import BaseModel, Field

Visibility = Literal["active", "archived", "all"]


class BulkIdsIn(BaseModel):
    ids: List[int] = Field(min_length=1, max_length=200)


class BulkItemResult(BaseModel):
    id: int
    ok: bool
    detail: Optional[str] = None


class BulkActionOut(BaseModel):
    succeeded: List[int]
    failed: List[BulkItemResult]
