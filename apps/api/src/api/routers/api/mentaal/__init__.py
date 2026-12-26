from fastapi import Depends, params
from utils.mistral import CallerNotAuthenticatedError, caller_credentials


def require_caller() -> None:
    if caller_credentials() is None:
        raise CallerNotAuthenticatedError("Open the app through its gateway to sign in")


dependencies: tuple[params.Depends, ...] = (Depends(require_caller),)
