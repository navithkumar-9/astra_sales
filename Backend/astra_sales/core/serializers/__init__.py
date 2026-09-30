# Serializers package
# Import serializers here as they are created.
# Follow Interface Segregation: create context-specific serializers
# e.g., LeadListSerializer, LeadDetailSerializer, LeadCreateSerializer
from .enquiry import EnquirySerializer, EnquiryReadSerializer, EnquiryFGDetailSerializer
from .email import EmailTemplateSerializer, EmailCampaignSerializer, EmailLogSerializer

__all__ = [
    "EnquirySerializer",
    "EnquiryReadSerializer",
    "EnquiryFGDetailSerializer",
    "EmailTemplateSerializer",
    "EmailCampaignSerializer",
    "EmailLogSerializer",
]
