import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SMSResult:
    accepted: bool
    provider: str
    detail: str


class SMSProvider:
    def send_otp(self, phone_number: str, code: str) -> SMSResult:
        raise NotImplementedError


class NullDevSMSProvider(SMSProvider):
    """Explicit non-production SMS adapter for local development and tests."""

    def send_otp(self, phone_number: str, code: str) -> SMSResult:
        masked = f"{phone_number[:4]}***{phone_number[-2:]}"
        logger.info("NullDevSMSProvider: OTP challenge generated for %s (not sent via real SMS)", masked)
        return SMSResult(
            accepted=True,
            provider="null_dev",
            detail="Non-production dev provider; no real SMS was sent.",
        )


def get_sms_provider() -> SMSProvider:
    return NullDevSMSProvider()
