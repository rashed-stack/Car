"""The robot's own certificate (design 2.6, CH-09): made on first start (no setup/tls/) and again only after a
factory reset (the folder is gone then). EC P-256, self-signed, CN and SAN risha.local only, CA false (critical),
digitalSignature, serverAuth, 20 years. The fingerprint is the SHA-256 of the DER certificate in upper-case hex;
the eye shows its first 32 hex digits in 8 groups of 4, on two lines of four groups. The page never prints it."""
from __future__ import annotations

import datetime as _dt
import hashlib
import os
import secrets
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from . import store

NAME = "risha.local"
YEARS = 20


def make_or_load(tls_dir, clock, fault=None) -> tuple:
    """-> (cert_path, key_path, made: bool)."""
    tls_dir = Path(tls_dir)
    cert_p, key_p = tls_dir / "cert.pem", tls_dir / "key.pem"
    if cert_p.exists() and key_p.exists():
        try:
            x509.load_pem_x509_certificate(store.read_plain(cert_p))
            serialization.load_pem_private_key(store.read_plain(key_p), password=None)
            return cert_p, key_p, False
        except (OSError, ValueError):
            pass     # a spoiled pair is replaced; the phones see a new fingerprint (the page's lost-robot screen)
    store.ensure_dir(tls_dir, 0o700)
    key = ec.generate_private_key(ec.SECP256R1())
    now = _dt.datetime.fromtimestamp(clock.wall(), _dt.timezone.utc)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, NAME)])
    cert = (x509.CertificateBuilder()
            .subject_name(subject).issuer_name(subject)
            .public_key(key.public_key())
            .serial_number(int.from_bytes(secrets.token_bytes(16), "big") >> 1)
            .not_valid_before(now - _dt.timedelta(days=1))
            .not_valid_after(now + _dt.timedelta(days=365 * YEARS + YEARS // 4))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(NAME)]), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=False, key_encipherment=False,
                                         data_encipherment=False, key_agreement=False, key_cert_sign=False,
                                         crl_sign=False, encipher_only=False, decipher_only=False), critical=True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .sign(key, hashes.SHA256()))
    key_pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption())
    store.write_atomic(key_p, key_pem, 0o600, fault=fault)
    store.write_atomic(cert_p, cert.public_bytes(serialization.Encoding.PEM), 0o644, fault=fault)
    os.chmod(tls_dir, 0o700)
    return cert_p, key_p, True


def fingerprint_hex(cert_pem: bytes) -> str:
    cert = x509.load_pem_x509_certificate(cert_pem)
    return hashlib.sha256(cert.public_bytes(serialization.Encoding.DER)).hexdigest().upper()


def fingerprint_for_eye(cert_pem: bytes) -> str:
    h = fingerprint_hex(cert_pem)[:32]
    groups = [h[i:i + 4] for i in range(0, 32, 4)]
    return " ".join(groups[:4]) + "\n" + " ".join(groups[4:])
