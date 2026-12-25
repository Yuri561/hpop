from datetime import datetime, timezone
import hashlib
from typing import Any
from uuid import UUID, uuid4

from faker import Faker

from config.config import settings
from enums.enums import TalentCategory
from enums.media_enums import MediaKind, MediaStatus
from enums.payment_enums import PaymentProviderName, PaymentStatus
from models.application import Application
from models.candidate import Candidate
from models.candidate_media import CandidateMedia
from models.payment import Payment
from services.payment_service import compute_registration_fee_htg

_SYNTHETIC_CITIES = (
    "Port-au-Prince",
    "Cap-Haïtien",
    "Jacmel",
    "Les Cayes",
    "Gonaïves",
    "Saint-Marc",
    "Jérémie",
)
_SYNTHETIC_GENDERS = ("Fi", "Gason", "Lòt", None)
_TALENT_VALUES = tuple(category.value for category in TalentCategory)


def make_faker(seed: int | None = None) -> Faker:
    """Create a Faker instance configured for synthetic-only H-POP test/dev data."""
    fake = Faker()
    if seed is not None:
        fake.seed_instance(seed)
    return fake


def build_candidate(
    fake: Faker | None = None,
    **overrides: Any,
) -> Candidate:
    """Build a synthetic ``Candidate`` ORM instance (no real candidate/minor PII)."""
    f = fake or make_faker()
    data: dict[str, Any] = {
        "id": uuid4(),
        "full_name": f"[DEMO] {f.first_name()} {f.last_name()}",
        "age": f.random_int(min=12, max=25),
        "gender": f.random_element(_SYNTHETIC_GENDERS),
        "city_commune": f.random_element(_SYNTHETIC_CITIES),
        "talent_category": f.random_element(_TALENT_VALUES),
        "height_cm": f.random_int(min=145, max=195),
        "weight_kg": round(f.pyfloat(min_value=45.0, max_value=95.0), 1),
        "talent_description": f.sentence(nb_words=10),
        "created_at": datetime.now(timezone.utc),
    }
    data.update(overrides)
    return Candidate(**data)


def build_application(
    candidate_id: UUID,
    owner_id: UUID | None = None,
    fake: Faker | None = None,
    **overrides: Any,
) -> Application:
    """Build a synthetic ``Application`` ORM instance linked to ``candidate_id``."""
    _ = fake
    now = datetime.now(timezone.utc)
    data: dict[str, Any] = {
        "id": uuid4(),
        "candidate_id": candidate_id,
        "owner_id": owner_id or uuid4(),
        "competition_year": 2027,
        "status": "draft",
        "created_at": now,
        "updated_at": now,
    }
    data.update(overrides)
    return Application(**data)


def build_candidate_media(
    application_id: UUID,
    fake: Faker | None = None,
    **overrides: Any,
) -> CandidateMedia:
    """Build a synthetic ``CandidateMedia`` ORM instance using opaque object keys."""
    f = fake or make_faker()
    media_id = overrides.pop("id", uuid4())
    kind = overrides.pop("kind", f.random_element((MediaKind.PHOTO, MediaKind.AUDITION_VIDEO)))
    kind_value = kind.value if isinstance(kind, MediaKind) else str(kind)
    is_photo = kind_value == MediaKind.PHOTO.value
    ext = "jpg" if is_photo else "mp4"
    content_type = "image/jpeg" if is_photo else "video/mp4"
    size_bytes = f.random_int(min=10_000, max=2_000_000) if is_photo else f.random_int(min=200_000, max=20_000_000)
    checksum = hashlib.sha256(f"{media_id}:{kind_value}".encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)

    data: dict[str, Any] = {
        "id": media_id,
        "application_id": application_id,
        "kind": kind_value,
        "status": MediaStatus.READY.value,
        "bucket_name": settings.media_bucket_name,
        "storage_key": f"applications/{application_id}/{kind_value}/{media_id}.{ext}",
        "content_type": content_type,
        "size_bytes": size_bytes,
        "sha256_checksum": checksum,
        "created_at": now,
        "updated_at": now,
        "deleted_at": None,
    }
    data.update(overrides)
    return CandidateMedia(**data)


def build_payment(
    application_id: UUID,
    *,
    age: int = 18,
    fake: Faker | None = None,
    **overrides: Any,
) -> Payment:
    """Build a synthetic ``Payment`` ORM instance with server-derived HTG fee."""
    f = fake or make_faker()
    payment_id = overrides.pop("id", uuid4())
    order_id = overrides.pop("order_id", f"hpop-{payment_id.hex}")
    provider = overrides.pop("provider", PaymentProviderName.MONCASH)
    provider_value = provider.value if isinstance(provider, PaymentProviderName) else str(provider)
    status = overrides.pop("status", f.random_element((PaymentStatus.PENDING, PaymentStatus.PAID)))
    status_value = status.value if isinstance(status, PaymentStatus) else str(status)
    amount = compute_registration_fee_htg(
        age,
        fee_minor_htg=settings.fee_minor_htg,
        fee_adult_htg=settings.fee_adult_htg,
    )
    now = datetime.now(timezone.utc)

    data: dict[str, Any] = {
        "id": payment_id,
        "application_id": application_id,
        "provider": provider_value,
        "order_id": order_id,
        "provider_reference": f"sim-{f.random_number(digits=8, fix_len=True)}"
        if status_value == PaymentStatus.PAID.value
        else None,
        "idempotency_key": f"idem-{payment_id.hex}",
        "amount": amount,
        "currency": "HTG",
        "status": status_value,
        "redirect_url": f"https://sandbox.moncashbutton.digicelgroup.com/Moncash-middleware/Payment/Redirect?token=sim-{payment_id.hex[:12]}",
        "created_at": now,
        "updated_at": now,
        "paid_at": now if status_value == PaymentStatus.PAID.value else None,
    }
    data.update(overrides)
    return Payment(**data)
