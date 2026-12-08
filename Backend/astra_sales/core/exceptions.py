from rest_framework.views import exception_handler
from core.response import error_response
import logging


def custom_exception_handler(exc, context): 
    response = exception_handler(exc, context)

    if response is not None:
        errors = response.data
        message = "An error occurred."
        if isinstance(errors, dict):
            if "detail" in errors:
                message = errors["detail"]
            elif "non_field_errors" in errors:
                nfe = errors["non_field_errors"]
                message = nfe[0] if isinstance(nfe, list) and nfe else str(nfe or message)
        elif isinstance(errors, list) and errors:
            message = errors[0]

        return error_response(
            message=message,
            errors=errors,
            status_code=response.status_code
        )

    logger = logging.getLogger(__name__)
    logger.exception("Unhandled server exception: %s", str(exc))

    return error_response(
        message="Internal Server Error",
        status_code=500
    )
