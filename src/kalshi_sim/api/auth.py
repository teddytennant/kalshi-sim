"""RSA keypair generation stub for Kalshi-style auth.

Real Kalshi uses POST /api_keys/generate (requires existing key) and returns PEM private key once.
For Phase 1 educational use we expose a convenient unauthenticated endpoint that
generates a fresh RSA 2048 keypair and returns the private key + a synthetic api_key_id.

The private key is never stored. In Phase 2 we will:
- Accept public key upload (Create API Key flow)
- Verify KALSHI-ACCESS-SIGNATURE on every protected call using the stored pubkey.
"""
import logging
from uuid import uuid4

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..models.api import GenerateApiKeyRequest, GenerateApiKeyResponse
from ..models.db import ApiKey, User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/trade-api/v2", tags=["auth"])


@router.post("/api_keys/generate", response_model=GenerateApiKeyResponse)
async def generate_api_key(
    body: GenerateApiKeyRequest,
    db: Session = Depends(get_db),
):
    """Generate RSA-2048 keypair. Returns private PEM (save it now!) + synthetic key_id.

    This is the educational equivalent of Kalshi's generate flow.
    """
    # For demo: ensure a demo user exists (Phase 2 will use real user from TUI)
    demo_user = db.query(User).filter(User.username == "demo_trader").first()
    if not demo_user:
        demo_user = User(username="demo_trader", display_name="Demo Trader (Phase 1)")
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)

        # Give them a paper account
        from ..models.db import PaperAccount
        pa = PaperAccount(user_id=demo_user.id, balance_cents=2_500_000)
        db.add(pa)
        db.commit()

    # Generate real RSA keypair
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    pem_private = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")

    # Public key (we could store it for later verification in Phase 2)
    public_key = private_key.public_key()
    _ = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )  # not stored in Phase 1 stub

    api_key_id = f"ks_live_{uuid4().hex[:12]}"

    # Record in DB (store only the public portion + metadata; private is returned once)
    key_record = ApiKey(
        user_id=demo_user.id,
        key_id=api_key_id,
        name=body.name,
        scopes=body.scopes,
    )
    db.add(key_record)
    db.commit()

    logger.info(f"Generated API key {api_key_id} for demo user")

    return GenerateApiKeyResponse(
        api_key_id=api_key_id,
        private_key=pem_private,
        name=body.name,
        note="SAVE THIS PRIVATE KEY IMMEDIATELY. It will never be shown again. (educational stub)",
    )


@router.get("/api_keys")
async def list_api_keys(db: Session = Depends(get_db)):
    """List keys we have issued (demo)."""
    keys = db.query(ApiKey).all()
    return {
        "keys": [
            {"api_key_id": k.key_id, "name": k.name, "scopes": k.scopes, "created_at": k.created_at}
            for k in keys
        ]
    }
