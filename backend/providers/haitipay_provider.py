import logging

import httpx

from enums.payment_enums import PaymentProviderName, PaymentStatus
from providers.payment_provider import (
    PaymentInitResult,
    PaymentProviderConfigError,
    PaymentProviderError,
    PaymentVerificationResult,
)

logger = logging.getLogger(__name__)


class HaitiPayProvider:
    """Adapter skeleton for HaitiPay / LajanCash (collection & verification only).

    IMPORTANT: ``devportal.haitipay.com`` sandbox auth, exact endpoint paths,
    webhook signing scheme, and currency/fee rules are NOT yet verified in this
    repository. Do NOT hardcode unverified URLs or secrets:
    - Configure ``HAITIPAY_API_BASE_URL``, ``HAITIPAY_API_KEY``, and
      ``HAITIPAY_WEBHOOK_SECRET`` only after verifying them in the HaitiPay portal.
    - All calls fail closed with ``PaymentProviderConfigError`` until configured.
    """

    provider_name = PaymentProviderName.LAJANCASH

    def __init__(
        self,
        *,
        api_base_url: str | None,
        api_key: str | None,
        mode: str = "sandbox",
        timeout_seconds: float = 15.0,
        http_client: httpx.Client | None = None,
    ):
        if mode not in {"sandbox", "live"}:
            raise PaymentProviderConfigError(
                f"Invalid HaitiPay mode '{mode}'. Expected 'sandbox' or 'live'."
            )
        self._api_base_url = api_base_url.rstrip("/") if api_base_url else None
        self._api_key = api_key
        self._mode = mode
        self._timeout = timeout_seconds
        self._http_client = http_client

    def _ensure_configured(self) -> tuple[str, str]:
        if not self._api_base_url or not self._api_key:
            raise PaymentProviderConfigError(
                "HaitiPay/LajanCash integration is not configured yet. Verify sandbox "
                "auth and endpoints on devportal.haitipay.com, then set "
                "HAITIPAY_API_BASE_URL and HAITIPAY_API_KEY."
            )
        return self._api_base_url, self._api_key

    def _get_client(self) -> tuple[httpx.Client, bool]:
        if self._http_client is not None:
            return self._http_client, False
        return httpx.Client(timeout=self._timeout), True

    def create_payment(self, *, order_id: str, amount_htg: int) -> PaymentInitResult:
        """Initialize a LajanCash checkout session once endpoints are configured."""
        if amount_htg <= 0:
            raise ValueError("amount_htg must be a positive integer.")

        base_url, api_key = self._ensure_configured()
        client, should_close = self._get_client()
        try:
            response = client.post(
                f"{base_url}/v1/payments",
                json={
                    "order_id": order_id,
                    "amount": amount_htg,
                    "currency": "HTG",
                },
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
            )
        except httpx.HTTPError as exc:
            logger.warning("haitipay_create_network_error mode=%s", self._mode)
            raise PaymentProviderError("Unable to reach HaitiPay endpoint.") from exc
        finally:
            if should_close:
                client.close()

        if response.status_code >= 400:
            logger.warning(
                "haitipay_create_failed mode=%s status=%d",
                self._mode,
                response.status_code,
            )
            raise PaymentProviderError(
                f"HaitiPay returned HTTP {response.status_code} creating payment."
            )

        data = response.json()
        payment_token = data.get("token") or data.get("payment_token")
        redirect_url = data.get("redirect_url") or data.get("checkout_url")
        if not payment_token or not redirect_url:
            raise PaymentProviderError(
                "HaitiPay response omitted payment token or redirect URL."
            )

        logger.info(
            "haitipay_payment_created mode=%s order_id=%s amount_htg=%d",
            self._mode,
            order_id,
            amount_htg,
        )
        return PaymentInitResult(
            provider=self.provider_name,
            order_id=order_id,
            payment_token=str(payment_token),
            redirect_url=str(redirect_url),
        )

    def _parse_verification(
        self,
        data: dict,
        *,
        fallback_order_id: str | None = None,
        fallback_transaction_id: str | None = None,
    ) -> PaymentVerificationResult:
        raw_status = str(data.get("status") or "").strip().lower()
        if raw_status in {"paid", "successful", "success", "completed"}:
            status = PaymentStatus.PAID
        elif raw_status in {"failed", "cancelled", "canceled", "rejected", "error"}:
            status = PaymentStatus.FAILED
        elif raw_status == "refunded":
            status = PaymentStatus.REFUNDED
        else:
            status = PaymentStatus.PENDING

        raw_amount = data.get("amount")
        amount_htg: int | None = None
        if raw_amount is not None:
            try:
                numeric = float(str(raw_amount))
                amount_htg = int(numeric) if numeric.is_integer() else None
            except ValueError:
                amount_htg = None

        return PaymentVerificationResult(
            provider=self.provider_name,
            order_id=str(data.get("order_id") or fallback_order_id)
            if (data.get("order_id") or fallback_order_id)
            else None,
            provider_reference=str(
                data.get("transaction_id")
                or data.get("provider_reference")
                or fallback_transaction_id
            )
            if (
                data.get("transaction_id")
                or data.get("provider_reference")
                or fallback_transaction_id
            )
            else None,
            amount_htg=amount_htg,
            currency=str(data.get("currency") or "HTG").upper(),
            status=status,
            raw_message=raw_status or None,
        )

    def retrieve_by_transaction_id(
        self, transaction_id: str
    ) -> PaymentVerificationResult:
        base_url, api_key = self._ensure_configured()
        client, should_close = self._get_client()
        try:
            response = client.get(
                f"{base_url}/v1/payments/{transaction_id}",
                headers={
                    "Accept": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
            )
        except httpx.HTTPError as exc:
            logger.warning("haitipay_retrieve_network_error mode=%s", self._mode)
            raise PaymentProviderError("Unable to reach HaitiPay endpoint.") from exc
        finally:
            if should_close:
                client.close()

        if response.status_code >= 400:
            raise PaymentProviderError(
                f"HaitiPay returned HTTP {response.status_code} verifying transaction."
            )
        return self._parse_verification(
            response.json(), fallback_transaction_id=transaction_id
        )

    def retrieve_by_order_id(self, order_id: str) -> PaymentVerificationResult:
        base_url, api_key = self._ensure_configured()
        client, should_close = self._get_client()
        try:
            response = client.get(
                f"{base_url}/v1/payments",
                params={"order_id": order_id},
                headers={
                    "Accept": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
            )
        except httpx.HTTPError as exc:
            logger.warning("haitipay_retrieve_network_error mode=%s", self._mode)
            raise PaymentProviderError("Unable to reach HaitiPay endpoint.") from exc
        finally:
            if should_close:
                client.close()

        if response.status_code >= 400:
            raise PaymentProviderError(
                f"HaitiPay returned HTTP {response.status_code} verifying order."
            )
        return self._parse_verification(response.json(), fallback_order_id=order_id)
