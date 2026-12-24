"""Real RSA-3072 + RSA-PSS + SHA-256 digital signature cryptography.

Plain-English summary for beginners:
- Each trusted publisher gets an RSA 3072-bit KEY PAIR:
    * Private key (stays secret on the server in `keys/`): creates signatures.
    * Public key (stored in the `signing_keys` table): anyone can use it to
      verify signatures, but nobody can forge a signature with it.
- To SIGN a PDF: we read its exact bytes, hash them with SHA-256, and sign that
  digest using RSA-PSS padding.
- To VERIFY a PDF: we load the trusted public key and mathematically check
  whether the signature matches the exact uploaded bytes. Changing even a
  single bit in the PDF causes verification to fail immediately (TAMPERED).
"""

import base64
import hashlib
from pathlib import Path
from uuid import uuid4

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

ALGORITHM_LABEL = "RSA-PSS-3072-SHA256"
RSA_KEY_SIZE = 3072


def sha256_hex(data: bytes) -> str:
    """Compute the lowercase hex SHA-256 digest of exact document bytes."""
    return hashlib.sha256(data).hexdigest()


def public_key_fingerprint(public_key_pem: str) -> str:
    """Compute a readable SHA-256 fingerprint for identifying a public key."""
    return hashlib.sha256(public_key_pem.encode("utf-8")).hexdigest()


def generate_rsa_keypair(keys_dir: Path, *, is_development_key: bool = True) -> dict[str, str]:
    """Generate a real RSA 3072-bit key pair and persist the private key server-side.

    Returns metadata safe for database storage. The private key PEM is NEVER
    returned to callers or sent to the frontend.
    """
    keys_root = keys_dir.resolve()
    keys_root.mkdir(parents=True, exist_ok=True)

    prefix = "cs-rsa-dev" if is_development_key else "cs-rsa"
    key_id = f"{prefix}-{uuid4().hex[:12]}"

    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=RSA_KEY_SIZE,
    )
    public_key = private_key.public_key()

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    private_filename = f"{key_id}.private.pem"
    private_path = (keys_root / private_filename).resolve()
    if private_path.parent != keys_root:
        raise ValueError("Unsafe key storage path detected.")

    private_path.write_bytes(private_pem)
    try:
        # Best-effort restrictive permissions (effective on POSIX; safe no-op on Windows).
        private_path.chmod(0o600)
    except OSError:
        pass

    return {
        "key_id": key_id,
        "algorithm": ALGORITHM_LABEL,
        "public_key_pem": public_pem,
        "private_key_filename": private_filename,
        "key_fingerprint": public_key_fingerprint(public_pem),
    }


def _load_private_key(keys_dir: Path, private_key_filename: str) -> rsa.RSAPrivateKey:
    """Safely load a server-side RSA private key inside `keys_dir`."""
    keys_root = keys_dir.resolve()
    key_path = (keys_root / private_key_filename).resolve()
    if key_path.parent != keys_root or not key_path.is_file():
        raise FileNotFoundError("Signing private key is unavailable on the server.")

    key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    if not isinstance(key, rsa.RSAPrivateKey):
        raise TypeError("Stored private key is not an RSA key.")
    return key


def sign_bytes_rsa_pss(
    document_bytes: bytes,
    keys_dir: Path,
    private_key_filename: str,
) -> tuple[str, str]:
    """Sign exact PDF bytes with RSA-PSS + SHA-256.

    Returns `(signature_base64, document_sha256_hex)`.
    """
    private_key = _load_private_key(keys_dir, private_key_filename)
    signature = private_key.sign(
        document_bytes,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH,
        ),
        hashes.SHA256(),
    )
    return base64.b64encode(signature).decode("ascii"), sha256_hex(document_bytes)


def verify_bytes_rsa_pss(
    document_bytes: bytes,
    signature_b64: str,
    public_key_pem: str,
) -> bool:
    """Verify an RSA-PSS + SHA-256 signature directly using the public key."""
    try:
        signature = base64.b64decode(signature_b64.encode("ascii"), validate=True)
        public_key = serialization.load_pem_public_key(public_key_pem.encode("utf-8"))
        if not isinstance(public_key, rsa.RSAPublicKey):
            return False

        public_key.verify(
            signature,
            document_bytes,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False
