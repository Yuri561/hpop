import unittest

import httpx

from enums.payment_enums import PaymentProviderName, PaymentStatus
from providers.haitipay_provider import HaitiPayProvider
from providers.payment_provider import PaymentProviderConfigError


class HaitiPayProviderTestCase(unittest.TestCase):
    def test_fails_closed_when_unconfigured(self):
        provider = HaitiPayProvider(api_base_url=None, api_key=None)
        with self.assertRaises(PaymentProviderConfigError):
            provider.create_payment(order_id="hpop-order-1", amount_htg=250)
        with self.assertRaises(PaymentProviderConfigError):
            provider.retrieve_by_transaction_id("tx-1")
        with self.assertRaises(PaymentProviderConfigError):
            provider.retrieve_by_order_id("hpop-order-1")

    def test_rejects_invalid_mode(self):
        with self.assertRaises(PaymentProviderConfigError):
            HaitiPayProvider(api_base_url="https://example.local", api_key="k", mode="dev")

    def test_create_and_verify_contract_with_mock_transport(self):
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "POST" and request.url.path == "/v1/payments":
                return httpx.Response(
                    201,
                    json={
                        "token": "hp-tok-1",
                        "redirect_url": "https://sandbox.haitipay.example/checkout/hp-tok-1",
                    },
                )
            if request.method == "GET" and request.url.path == "/v1/payments/tx-hp-1":
                return httpx.Response(
                    200,
                    json={
                        "order_id": "hpop-order-2",
                        "transaction_id": "tx-hp-1",
                        "amount": 500,
                        "currency": "HTG",
                        "status": "paid",
                    },
                )
            return httpx.Response(404)

        client = httpx.Client(transport=httpx.MockTransport(handler))
        provider = HaitiPayProvider(
            api_base_url="https://sandbox.haitipay.example",
            api_key="test-key",
            mode="sandbox",
            http_client=client,
        )

        self.assertEqual(provider.provider_name, PaymentProviderName.LAJANCASH)
        init = provider.create_payment(order_id="hpop-order-2", amount_htg=500)
        self.assertEqual(init.payment_token, "hp-tok-1")
        self.assertIn("hp-tok-1", init.redirect_url)

        verified = provider.retrieve_by_transaction_id("tx-hp-1")
        self.assertEqual(verified.status, PaymentStatus.PAID)
        self.assertEqual(verified.amount_htg, 500)
        self.assertEqual(verified.currency, "HTG")
        self.assertEqual(verified.order_id, "hpop-order-2")
        self.assertEqual(verified.provider_reference, "tx-hp-1")

    def test_no_payout_methods_exposed(self):
        self.assertFalse(hasattr(HaitiPayProvider, "transfer"))
        self.assertFalse(hasattr(HaitiPayProvider, "payout"))
