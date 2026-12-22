from dataclasses import dataclass

from enums.payment_enums import PaymentProviderName
from providers.payment_provider import (
    PaymentProviderConfigError,
    PaymentProviderProtocol,
)


@dataclass(frozen=True)
class RegisteredProvider:
    adapter: PaymentProviderProtocol
    webhook_secret: str | None = None


class PaymentProviderRegistry:
    """Runtime registry mapping ``PaymentProviderName`` to provider adapters."""

    def __init__(self) -> None:
        self._entries: dict[PaymentProviderName, RegisteredProvider] = {}

    def register(
        self,
        adapter: PaymentProviderProtocol,
        *,
        webhook_secret: str | None = None,
    ) -> None:
        self._entries[adapter.provider_name] = RegisteredProvider(
            adapter=adapter,
            webhook_secret=webhook_secret,
        )

    def get(self, provider_name: PaymentProviderName) -> RegisteredProvider:
        entry = self._entries.get(provider_name)
        if entry is None:
            raise PaymentProviderConfigError(
                f"Payment provider '{provider_name.value}' is not registered."
            )
        return entry

    def get_adapter(self, provider_name: PaymentProviderName) -> PaymentProviderProtocol:
        return self.get(provider_name).adapter

    def get_webhook_secret(self, provider_name: PaymentProviderName) -> str | None:
        return self.get(provider_name).webhook_secret

    @property
    def registered_names(self) -> tuple[PaymentProviderName, ...]:
        return tuple(self._entries.keys())
