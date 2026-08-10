import logging
from typing import Dict, Any
from django.template import Template, Context
from django.utils.html import escape

logger = logging.getLogger(__name__)


class TemplateService:
    """
    Service for rendering email templates safely with context variables.
    Enforces Header Injection Prevention and XSS protection.
    Follows Single Responsibility Principle (SRP).
    """

    @staticmethod
    def sanitize_header_value(value: str) -> str:
        """
        Sanitize string values destined for email headers (Subject, To, From).
        Strips newline characters (\\r, \\n) to prevent Email Header Injection attacks.
        """
        if not value:
            return ""
        return str(value).replace("\r", "").replace("\n", "").strip()

    @staticmethod
    def render_template(template_str: str, context_data: Dict[str, Any]) -> str:
        """
        Render a Django template string with the provided context dictionary.
        Escapes dynamic values to prevent injection.
        """
        try:
            template = Template(template_str)
            escaped_context = {
                key: escape(val) if isinstance(val, str) else val
                for key, val in context_data.items()
            }
            context = Context(escaped_context)
            return template.render(context)
        except Exception as e:
            logger.error(f"Template rendering failed: {e}")
            raise ValueError(f"Failed to render template: {e}")
