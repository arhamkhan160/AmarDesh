"""§9.3 — escrow-in payment gateway integration (bKash/Nagad). Real
merchant-API calls are provider-specific and need sandbox credentials this
build doesn't have; PAYMENT_GATEWAY_MODE=sandbox (the default) returns a
deterministic synthetic reference so the rest of the escrow workflow
(state transitions, notifications, ledger) is fully wired end-to-end.
Swap in the real bKash/Nagad checkout-create + webhook-verify calls here
when credentials exist — nothing else in sponsorship/marketplace services
needs to change, they only ever see `payment_reference` back."""

import secrets

from shared.config import get_settings


async def charge(gateway: str, amount: float) -> str:
    settings = get_settings()
    if settings.payment_gateway_mode == "sandbox":
        return f"SANDBOX-{gateway.upper()}-{secrets.token_hex(6)}"
    raise NotImplementedError(
        f"Live {gateway} integration not configured — set PAYMENT_GATEWAY_MODE=sandbox "
        "or wire in real merchant credentials here"
    )
