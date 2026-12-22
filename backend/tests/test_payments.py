from datetime import datetime, timezone
import hashlib
import hmac
import json
import time
from types import SimpleNamespace
import unittest
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import httpx
from sqlalchemy.exc import IntegrityError

from config.config import Settings
from dependencies.media_dependencies import (
    AuthPrincipal,
    get_application_repository,
    get_current_principal,
)
from dependencies.payment_dependencies import get_payment_service
from enums.payment_enums import PaymentProviderName, PaymentStatus
from main import app
from providers.moncash_provider import MonCashProvider
from providers.payment_provider import (
    PaymentInitResult,
    PaymentProviderConfigError,
    PaymentVerificationResult,
)
from providers.provider_registry import PaymentProviderRegistry
from services.payment_service import (
    PaymentService,
    PaymentValidationError,
    compute_registration_fee_htg,
)
from start.env_guards import StartupConfigError, validate_startup_settings


class FakeApplicationRepository:
    def __init__(self, ownership: dict[UUID, UUID], ages: dict[UUID, int]):
        self.ownership = ownership
        self.ages = ages

    def is_owned_by(self, application_id: UUID, owner_id: UUID) -> bool:
        return self.ownership.get(application_id) == owner_id

    def get_candidate_age(self, application_id: UUID) -> int | None:
        return self.ages.get(application_id)


class FakePaymentRepository:
    def __init__(self):
        self.records: dict[UUID, SimpleNamespace] = {}

    def create(
        self,
        *,
        payment_id: UUID,
        application_id: UUID,
        provider: PaymentProviderName,
        order_id: str,
        idempotency_key: str,
        amount: int,
        currency: str = "HTG",
        status: PaymentStatus = PaymentStatus.PENDING,
        redirect_url: str | None = None,
    ) -> SimpleNamespace:
        now = datetime.now(timezone.utc)
        rec = SimpleNamespace(
            id=payment_id,
            application_id=application_id,
            provider=provider.value,
            order_id=order_id,
            provider_reference=None,
            idempotency_key=idempotency_key,
            amount=amount,
            currency=currency,
            status=status.value,
            redirect_url=redirect_url,
            created_at=now,
            updated_at=now,
            paid_at=None,
        )
        self.records[payment_id] = rec
        return rec

    def get_by_order_id(self, order_id: str) -> SimpleNamespace | None:
        return next((r for r in self.records.values() if r.order_id == order_id), None)

    def get_by_idempotency_key(self, idempotency_key: str) -> SimpleNamespace | None:
        return next(
            (r for r in self.records.values() if r.idempotency_key == idempotency_key),
            None,
        )

    def get_by_provider_reference(
        self, provider: PaymentProviderName, provider_reference: str
    ) -> SimpleNamespace | None:
        return next(
            (
                r
                for r in self.records.values()
                if r.provider == provider.value
                and r.provider_reference == provider_reference
            ),
            None,
        )

    def list_by_application(
        self, application_id: UUID, *, limit: int = 50, offset: int = 0
    ) -> tuple[list[SimpleNamespace], int]:
        matched = [r for r in self.records.values() if r.application_id == application_id]
        matched.sort(key=lambda r: r.created_at, reverse=True)
        return matched[offset : offset + limit], len(matched)

    def set_redirect_url(self, record: SimpleNamespace, redirect_url: str) -> SimpleNamespace:
        record.redirect_url = redirect_url
        record.updated_at = datetime.now(timezone.utc)
        return record

    def update_status(
        self,
        record: SimpleNamespace,
        *,
        status: PaymentStatus,
        provider_reference: str | None = None,
        paid_at: datetime | None = None,
    ) -> SimpleNamespace:
        record.status = status.value
        if provider_reference is not None:
            record.provider_reference = provider_reference
        if paid_at is not None:
            record.paid_at = paid_at
        record.updated_at = datetime.now(timezone.utc)
        return record


class FakeMonCashProvider:
    provider_name = PaymentProviderName.MONCASH

    def __init__(self):
        self.create_calls = 0
        self.verify_calls = 0
        self.next_verification: PaymentVerificationResult | None = None

    def create_payment(self, *, order_id: str, amount_htg: int) -> PaymentInitResult:
        self.create_calls += 1
        return PaymentInitResult(
            provider=self.provider_name,
            order_id=order_id,
            payment_token=f"tok-{order_id}",
            redirect_url=f"https://sandbox.moncashbutton.digicelgroup.com/Moncash-middleware/Payment/Redirect?token=tok-{order_id}",
        )

    def retrieve_by_transaction_id(self, transaction_id: str) -> PaymentVerificationResult:
        self.verify_calls += 1
        assert self.next_verification is not None
        return self.next_verification

    def retrieve_by_order_id(self, order_id: str) -> PaymentVerificationResult:
        self.verify_calls += 1
        assert self.next_verification is not None
        return self.next_verification


class PaymentFeeTestCase(unittest.TestCase):
    def test_server_derived_fees(self):
        self.assertEqual(compute_registration_fee_htg(12), 250)
        self.assertEqual(compute_registration_fee_htg(15), 250)
        self.assertEqual(compute_registration_fee_htg(16), 500)
        self.assertEqual(compute_registration_fee_htg(25), 500)

    def test_rejects_ineligible_age(self):
        with self.assertRaises(PaymentValidationError):
            compute_registration_fee_htg(11)
        with self.assertRaises(PaymentValidationError):
            compute_registration_fee_htg(26)


class MonCashProviderTestCase(unittest.TestCase):
    def test_caches_oauth_token_and_tolerates_pdf_typos(self):
        calls = {"oauth": 0, "create": 0, "retrieve": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path.endswith("/oauth/token"):
                calls["oauth"] += 1
                return httpx.Response(200, json={"access_token": "secret-tok", "expires_in": 59})
            if request.url.path.endswith("/v1/CreatePayment"):
                calls["create"] += 1
                return httpx.Response(
                    200,
                    json={"payment_token": {"token": "pay-tok-123"}},
                )
            if request.url.path.endswith("/v1/RetrieveTransactionPayment"):
                calls["retrieve"] += 1
                return httpx.Response(
                    200,
                    json={
                        "payment": {
                            "orderld": "hpop-order-1",
                            "transactionld": "tx-999",
                            "cost": 250,
                            "message": "successful",
                        }
                    },
                )
            return httpx.Response(404)

        client = httpx.Client(transport=httpx.MockTransport(handler))
        provider = MonCashProvider(
            client_id="cid",
            client_secret="csec",
            mode="sandbox",
            http_client=client,
        )

        init = provider.create_payment(order_id="hpop-order-1", amount_htg=250)
        self.assertIn("Payment/Redirect?token=pay-tok-123", init.redirect_url)

        verified = provider.retrieve_by_transaction_id("tx-999")
        self.assertEqual(verified.status, PaymentStatus.PAID)
        self.assertEqual(verified.order_id, "hpop-order-1")
        self.assertEqual(verified.provider_reference, "tx-999")
        self.assertEqual(verified.amount_htg, 250)
        self.assertEqual(calls["oauth"], 1)  # Token reused across both API calls.

    def test_no_payout_methods_exposed(self):
        self.assertFalse(hasattr(MonCashProvider, "transfer"))
        self.assertFalse(hasattr(MonCashProvider, "get_prefunded_balance"))


class PaymentAPITestCase(unittest.TestCase):
    def setUp(self):
        self.owner_id = uuid4()
        self.minor_app_id = uuid4()
        self.adult_app_id = uuid4()
        self.other_app_id = uuid4()
        self.webhook_secret = "whsec-test-secret"

        self.app_repo = FakeApplicationRepository(
            ownership={
                self.minor_app_id: self.owner_id,
                self.adult_app_id: self.owner_id,
                self.other_app_id: uuid4(),
            },
            ages={
                self.minor_app_id: 14,
                self.adult_app_id: 21,
                self.other_app_id: 19,
            },
        )
        self.payment_repo = FakePaymentRepository()
        self.provider = FakeMonCashProvider()
        self.service = PaymentService(
            repository=self.payment_repo,
            application_repository=self.app_repo,
            provider=self.provider,
            webhook_secret=self.webhook_secret,
        )
        self.principal = AuthPrincipal(user_id=self.owner_id, role="candidate")
        app.dependency_overrides[get_current_principal] = lambda: self.principal
        app.dependency_overrides[get_application_repository] = lambda: self.app_repo
        app.dependency_overrides[get_payment_service] = lambda: self.service
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()

    def _signed_headers(self, body: bytes, *, timestamp: int | None = None) -> dict[str, str]:
        ts = str(int(time.time()) if timestamp is None else timestamp)
        signed_payload = f"{ts}.".encode("utf-8") + body
        sig = hmac.new(
            self.webhook_secret.encode("utf-8"), signed_payload, hashlib.sha256
        ).hexdigest()
        return {
            "Content-Type": "application/json",
            "X-Webhook-Timestamp": ts,
            "X-Webhook-Signature": sig,
        }

    def test_unauthenticated_returns_401(self):
        app.dependency_overrides.pop(get_current_principal, None)
        resp = self.client.post(
            f"/api/v1/applications/{self.minor_app_id}/payments",
            json={"provider": "moncash"},
        )
        self.assertEqual(resp.status_code, 401)

    def test_non_owner_returns_403(self):
        resp = self.client.post(
            f"/api/v1/applications/{self.other_app_id}/payments",
            json={"provider": "moncash"},
        )
        self.assertEqual(resp.status_code, 403)

    def test_rejects_client_supplied_amount_or_card_fields(self):
        resp = self.client.post(
            f"/api/v1/applications/{self.minor_app_id}/payments",
            json={"provider": "moncash", "amount": 1},
        )
        self.assertEqual(resp.status_code, 422)

        resp_card = self.client.post(
            f"/api/v1/applications/{self.minor_app_id}/payments",
            json={"provider": "moncash", "card_number": "4111111111111111"},
        )
        self.assertEqual(resp_card.status_code, 422)

    def test_init_computes_server_fee_and_is_idempotent(self):
        idem_key = "idem-minor-0001"
        first = self.client.post(
            f"/api/v1/applications/{self.minor_app_id}/payments",
            json={"provider": "moncash", "idempotency_key": idem_key},
        )
        self.assertEqual(first.status_code, 201)
        data1 = first.json()
        self.assertEqual(data1["amount"], 250)
        self.assertEqual(data1["currency"], "HTG")
        self.assertEqual(data1["status"], "pending")

        second = self.client.post(
            f"/api/v1/applications/{self.minor_app_id}/payments",
            json={"provider": "moncash", "idempotency_key": idem_key},
        )
        self.assertEqual(second.status_code, 201)
        self.assertEqual(second.json()["id"], data1["id"])
        self.assertEqual(self.provider.create_calls, 1)

        adult = self.client.post(
            f"/api/v1/applications/{self.adult_app_id}/payments",
            json={"provider": "moncash"},
        )
        self.assertEqual(adult.status_code, 201)
        self.assertEqual(adult.json()["amount"], 500)

        # Cross-application reuse of the same idempotency key returns 409.
        conflict = self.client.post(
            f"/api/v1/applications/{self.adult_app_id}/payments",
            json={"provider": "moncash", "idempotency_key": idem_key},
        )
        self.assertEqual(conflict.status_code, 409)

    def test_webhook_verifies_signature_and_queries_provider(self):
        init = self.client.post(
            f"/api/v1/applications/{self.minor_app_id}/payments",
            json={"provider": "moncash"},
        ).json()
        order_id = init["order_id"]

        raw_payload = json.dumps({"transactionId": "tx-12345", "orderId": order_id}).encode()
        bad_sig = self.client.post(
            "/api/v1/payments/webhook",
            content=raw_payload,
            headers={
                "Content-Type": "application/json",
                "X-Webhook-Timestamp": str(int(time.time())),
                "X-Webhook-Signature": "bad",
            },
        )
        self.assertEqual(bad_sig.status_code, 401)
        self.assertEqual(self.provider.verify_calls, 0)

        missing_ts = self.client.post(
            "/api/v1/payments/webhook",
            content=raw_payload,
            headers={"Content-Type": "application/json", "X-Webhook-Signature": "bad"},
        )
        self.assertEqual(missing_ts.status_code, 401)

        stale_ts = self.client.post(
            "/api/v1/payments/webhook",
            content=raw_payload,
            headers=self._signed_headers(raw_payload, timestamp=int(time.time()) - 999),
        )
        self.assertEqual(stale_ts.status_code, 401)

        self.provider.next_verification = PaymentVerificationResult(
            provider=PaymentProviderName.MONCASH,
            order_id=order_id,
            provider_reference="tx-12345",
            amount_htg=250,
            currency="HTG",
            status=PaymentStatus.PAID,
        )
        good_sig = self.client.post(
            "/api/v1/payments/webhook",
            content=raw_payload,
            headers=self._signed_headers(raw_payload),
        )
        self.assertEqual(good_sig.status_code, 200)
        body = good_sig.json()
        self.assertEqual(body["status"], "paid")
        self.assertEqual(body["provider_reference"], "tx-12345")
        self.assertIsNotNone(body["paid_at"])

        # Duplicate webhook is idempotent.
        dup = self.client.post(
            "/api/v1/payments/webhook",
            content=raw_payload,
            headers=self._signed_headers(raw_payload),
        )
        self.assertEqual(dup.status_code, 200)
        self.assertEqual(dup.json()["status"], "paid")

    def test_webhook_rejects_amount_mismatch(self):
        init = self.client.post(
            f"/api/v1/applications/{self.adult_app_id}/payments",
            json={"provider": "moncash"},
        ).json()
        order_id = init["order_id"]

        self.provider.next_verification = PaymentVerificationResult(
            provider=PaymentProviderName.MONCASH,
            order_id=order_id,
            provider_reference="tx-mismatch",
            amount_htg=250,  # Should be 500 HTG for age 21.
            currency="HTG",
            status=PaymentStatus.PAID,
        )
        raw_payload = json.dumps({"transactionId": "tx-mismatch", "orderId": order_id}).encode()
        resp = self.client.post(
            "/api/v1/payments/webhook",
            content=raw_payload,
            headers=self._signed_headers(raw_payload),
        )
        self.assertEqual(resp.status_code, 409)

    def test_live_mode_requires_webhook_secret_and_credentials(self):
        live_missing_secret = Settings(
            _env_file=None,
            supabase_url="https://example.supabase.co",
            supabase_key="valid-placeholder-key",
            moncash_mode="live",
            moncash_client_id="cid",
            moncash_client_secret="csec",
            moncash_webhook_secret=None,
        )
        with self.assertRaises(StartupConfigError):
            validate_startup_settings(live_missing_secret)

    def test_webhook_integrity_error_returns_409(self):
        init = self.client.post(
            f"/api/v1/applications/{self.minor_app_id}/payments",
            json={"provider": "moncash"},
        ).json()
        order_id = init["order_id"]

        def raise_integrity(*_args, **_kwargs):
            raise IntegrityError("UPDATE", {}, Exception("duplicate provider_reference"))

        self.payment_repo.update_status = raise_integrity
        self.provider.next_verification = PaymentVerificationResult(
            provider=PaymentProviderName.MONCASH,
            order_id=order_id,
            provider_reference="tx-dup-ref",
            amount_htg=250,
            currency="HTG",
            status=PaymentStatus.PAID,
        )
        raw_payload = json.dumps({"transactionId": "tx-dup-ref", "orderId": order_id}).encode()
        resp = self.client.post(
            "/api/v1/payments/webhook",
            content=raw_payload,
            headers=self._signed_headers(raw_payload),
        )
        self.assertEqual(resp.status_code, 409)

    def test_provider_registry_routes_multiple_providers(self):
        class FakeLajanCashProvider:
            provider_name = PaymentProviderName.LAJANCASH

            def create_payment(self, *, order_id: str, amount_htg: int) -> PaymentInitResult:
                return PaymentInitResult(
                    provider=self.provider_name,
                    order_id=order_id,
                    payment_token=f"lc-{order_id}",
                    redirect_url=f"https://haitipay.example/checkout/lc-{order_id}",
                )

            def retrieve_by_transaction_id(self, transaction_id: str) -> PaymentVerificationResult:
                return PaymentVerificationResult(
                    provider=self.provider_name,
                    order_id=None,
                    provider_reference=transaction_id,
                    amount_htg=250,
                    currency="HTG",
                    status=PaymentStatus.PAID,
                )

            def retrieve_by_order_id(self, order_id: str) -> PaymentVerificationResult:
                return PaymentVerificationResult(
                    provider=self.provider_name,
                    order_id=order_id,
                    provider_reference="lc-ref",
                    amount_htg=250,
                    currency="HTG",
                    status=PaymentStatus.PAID,
                )

        registry = PaymentProviderRegistry()
        registry.register(self.provider, webhook_secret=self.webhook_secret)
        registry.register(FakeLajanCashProvider(), webhook_secret="lc-secret")
        self.assertEqual(
            set(registry.registered_names),
            {PaymentProviderName.MONCASH, PaymentProviderName.LAJANCASH},
        )
        with self.assertRaises(PaymentProviderConfigError):
            registry.get_adapter(PaymentProviderName.MANUAL)

        multi_service = PaymentService(
            repository=self.payment_repo,
            application_repository=self.app_repo,
            provider_registry=registry,
        )
        app.dependency_overrides[get_payment_service] = lambda: multi_service

        mc = self.client.post(
            f"/api/v1/applications/{self.minor_app_id}/payments",
            json={"provider": "moncash"},
        )
        lc = self.client.post(
            f"/api/v1/applications/{self.minor_app_id}/payments",
            json={"provider": "lajancash"},
        )
        self.assertEqual(mc.status_code, 201)
        self.assertEqual(lc.status_code, 201)
        self.assertEqual(mc.json()["provider"], "moncash")
        self.assertEqual(lc.json()["provider"], "lajancash")
        self.assertIn("haitipay.example", lc.json()["redirect_url"])

    def test_list_payments_sets_no_store(self):
        self.client.post(
            f"/api/v1/applications/{self.minor_app_id}/payments",
            json={"provider": "moncash"},
        )
        resp = self.client.get(f"/api/v1/applications/{self.minor_app_id}/payments")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("cache-control"), "no-store")
        self.assertEqual(resp.json()["total"], 1)
