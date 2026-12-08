class TemplateService:
    """
    Service for sanitizing email header values safely.
    Enforces Header Injection Prevention.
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
