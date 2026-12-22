import logging
import threading
import time
from urllib.parse import quote

import httpx

from enums.payment_enums import PaymentProviderName, PaymentStatus
from providers.payment_provider import (
    PaymentInitResult,
    PaymentProviderAuthError,
    PaymentProviderConfigError,
    PaymentProviderError,
)
from providers.payment_provider import PaymentVerificationResult

logger = logging.getLogger(__name__)

_DEFAULT_HOSTS: dict[str, tuple[str, str]] = {
    "sandbox": (
        "https://sandbox.moncashbutton.digicelgroup.com/Api",
        "https://sandbox.moncashbutton.digicelgroup.com/Moncash-middleware",
    ),
    "live": (
        "https://moncashbutton.digicelgroup.com/Api",
        "https://moncashbutton.digicelgroup.com/Moncash-middleware",
    ),
}


def _first_present(mapping: dict, *keys: str) -> str | None:
    for key in keys:
        value = mapping.get(key)
        if value is not None and str(value).strip() != "":
            return str(value)
    return None


def _parse_int_amount(raw: object) -> int | None:
    if raw is None:
        return None
    try:
        numeric = float(str(raw))
    except ValueError:
        return None
    if numeric.is_integer():
        return int(numeric)
    return None


class MonCashProvider:
    """MonCash REST API adapter (collection & verification only — no payouts).

    Features:
    - Thread-safe OAuth ``client_credentials`` token caching with early refresh
      buffer (handles MonCash's short ~59s token TTL without fetching per call).
    - Defensive parsing for known MonCash PDF typos (``orderld`` / ``transactionld``).
    - Never logs OAuth tokens, secrets, or payer phone numbers.
    """

    provider_name = PaymentProviderName.MONCASH

    def __init__(
        self,
        *,
        client_id: str | None,
        client_secret: str | None,
        mode: str = "sandbox",
        api_base_url: str | None = None,
        gateway_base_url: str | None = None,
        timeout_seconds: float = 15.0,
        http_client: httpx.Client | None = None,
    ):
        if mode not in _DEFAULT_HOSTS:
            raise PaymentProviderConfigError(
                f"Invalid MonCash mode '{mode}'. Expected 'sandbox' or 'live'."
            )
        default_api_base, default_gateway_base = _DEFAULT_HOSTS[mode]
        self._client_id = client_id
        self._client_secret = client_secret
        self._mode = mode
        self._api_base_url = (api_base_url or default_api_base).rstrip("/")
        self._gateway_base_url = (gateway_base_url or default_gateway_base).rstrip("/")
        self._timeout = timeout_seconds
        self._http_client = http_client

        self._token_lock = threading.Lock()
        self._cached_token: str | None = None
        self._token_expires_at: float = 0.0

    def _ensure_credentials(self) -> tuple[str, str]:
        if not self._client_id or not self._client_secret:
            raise PaymentProviderConfigError(
                "MONCASH_CLIENT_ID and MONCASH_CLIENT_SECRET must be configured."
            )
        return self._client_id, self._client_secret

    def _get_client(self) -> tuple[httpx.Client, bool]:
        if self._http_client is not None:
            return self._http_client, False
        return httpx.Client(timeout=self._timeout), True

    def _get_access_token(self) -> str:
        now = time.monotonic()
        with self._token_lock:
            if self._cached_token and now < self._token_expires_at:
                return self._cached_token

            client_id, client_secret = self._ensure_credentials()
            client, should_close = self._get_client()
            try:
                response = client.post(
                    f"{self._api_base_url}/oauth/token",
                    data={"scope": "read,write", "grant_type": "client_credentials"},
                    auth=(client_id, client_secret),
                    headers={"Accept": "application/json"},
                )
            except httpx.HTTPError as exc:
                logger.warning("moncash_oauth_network_error mode=%s", self._mode)
                raise PaymentProviderAuthError("Unable to reach MonCash OAuth endpoint.") from exc
            finally:
                if should_close:
                    client.close()

            if response.status_code != 200:
                logger.warning(
                    "moncash_oauth_rejected mode=%s status=%d",
                    self._mode,
                    response.status_code,
                )
                raise PaymentProviderAuthError("MonCash OAuth authentication failed.")

            data = response.json()
            token = data.get("access_token")
            if not token:
                raise PaymentProviderAuthError("MonCash OAuth response omitted access_token.")

            try:
                expires_in = float(data.get("expires_in", 59))
            except (TypeError, ValueError):
                expires_in = 59.0
            # Refresh early (e.g., ~47s for a 59s TTL) so in-flight calls don't expire.
            safe_ttl = max(5.0, min(expires_in - 10.0, expires_in * 0.8))
            self._cached_token = str(token)
            self._token_expires_at = time.monotonic() + safe_ttl
            return self._cached_token

    def _authorized_post(self, path: str, payload: dict[str, object]) -> dict:
        token = self._get_access_token()
        client, should_close = self._get_client()
        try:
            response = client.post(
                f"{self._api_base_url}{path}",
                json=payload,
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {token}",
                },
            )
        except httpx.HTTPError as exc:
            logger.warning("moncash_request_network_error path=%s mode=%s", path, self._mode)
            raise PaymentProviderError(f"Network error calling MonCash {path}.") from exc
        finally:
            if should_close:
                client.close()

        if response.status_code >= 400:
            logger.warning(
                "moncash_request_failed path=%s mode=%s status=%d",
                path,
                self._mode,
                response.status_code,
            )
            raise PaymentProviderError(
                f"MonCash returned HTTP {response.status_code} for {path}."
            )
        return response.json()

    def create_payment(self, *, order_id: str, amount_htg: int) -> PaymentInitResult:
        if amount_htg <= 0:
            raise ValueError("amount_htg must be a positive integer.")

        data = self._authorized_post(
            "/v1/CreatePayment",
            {"amount": amount_htg, "orderId": order_id},
        )
        token_block = data.get("payment_token") or {}
        payment_token = token_block.get("token")
        if not payment_token:
            raise PaymentProviderError("MonCash CreatePayment omitted payment_token.token.")

        redirect_url = (
            f"{self._gateway_base_url}/Payment/Redirect?token={quote(str(payment_token))}"
        )
        logger.info(
            "moncash_payment_created mode=%s order_id=%s amount_htg=%d",
            self._mode,
            order_id,
            amount_htg,
        )
        return PaymentInitResult(
            provider=self.provider_name,
            order_id=order_id,
            payment_token=str(payment_token),
            redirect_url=redirect_url,
        )

    def _parse_verification(
        self,
        data: dict,
        *,
        fallback_order_id: str | None = None,
        fallback_transaction_id: str | None = None,
    ) -> PaymentVerificationResult:
        payment = data.get("payment") if isinstance(data.get("payment"), dict) else data
        # Handle known MonCash PDF typos: orderld / transactionld.
        order_id = _first_present(payment, "orderId", "orderld", "reference") or fallback_order_id
        provider_ref = (
            _first_present(payment, "transactionId", "transactionld", "transaction_id")
            or fallback_transaction_id
        )
        amount_htg = _parse_int_amount(payment.get("cost") or payment.get("amount"))
        message = str(payment.get("message") or data.get("message") or "").strip().lower()

        if message in {"successful", "success", "paid", "completed"}:
            status = PaymentStatus.PAID
        elif message in {"failed", "cancelled", "canceled", "rejected", "error"}:
            status = PaymentStatus.FAILED
        else:
            status = PaymentStatus.PENDING

        return PaymentVerificationResult(
            provider=self.provider_name,
            order_id=order_id,
            provider_reference=provider_ref,
            amount_htg=amount_htg,
            currency="HTG",
            status=status,
            raw_message=message or None,
        )

    def retrieve_by_transaction_id(
        self, transaction_id: str
    ) -> PaymentVerificationResult:
        data = self._authorized_post(
            "/v1/RetrieveTransactionPayment",
            {"transactionId": transaction_id},
        )
        return self._parse_verification(data, fallback_transaction_id=transaction_id)

    def retrieve_by_order_id(self, order_id: str) -> PaymentVerificationResult:
        data = self._authorized_post(
            "/v1/RetrieveOrderPayment",
            {"orderId": order_id},
        )
        return self._parse_verification(data, fallback_order_id=order_id)
