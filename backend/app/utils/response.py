from typing import Any, Optional
from pydantic import BaseModel


class APIResponse(BaseModel):
    success: bool = True
    message: str = "OK"
    data: Optional[Any] = None


def success_response(data: Any = None, message: str = "OK"):
    return APIResponse(success=True, message=message, data=data)