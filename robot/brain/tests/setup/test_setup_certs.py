"""Round 7, stage S1 (set-up side): the robot's own certificate (design 2.6, CH-09; spec brain.local_page.transport)."""
import datetime as dt
import hashlib
import os
import shutil
import stat

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID

from risha_setup import certs
from setup_rig import Phone, Rig, pair_first, run, unlock


def scenario(fn):
    async def go():
        rig = Rig()
        try:
            await rig.start_mind()
            return await fn(rig)
        finally:
            await rig.close()
            rig.cleanup()
    return run(go())


def test_certificate_made_once_and_kept():
    rig = Rig()
    try:
        fp = rig.core.fingerprint_hex
        rig.restart()
        rig.restart()
        assert rig.core.fingerprint_hex == fp
        assert sum(1 for l in rig.core.audit.lines() if l["kind"] == "setup_start" and l["new_certificate"]) == 1
    finally:
        rig.cleanup()


def test_new_certificate_after_reset():
    rig = Rig()
    try:
        fp = rig.core.fingerprint_hex
        shutil.rmtree(rig.core.dir / "tls")                  # a factory reset makes the partition afresh
        rig.restart()
        assert rig.core.fingerprint_hex != fp
    finally:
        rig.cleanup()


def test_certificate_fields():
    rig = Rig()
    try:
        cert = x509.load_pem_x509_certificate(rig.core.cert_path.read_bytes())
        assert isinstance(cert.public_key(), ec.EllipticCurvePublicKey)
        assert cert.public_key().curve.name == "secp256r1"
        assert cert.subject.rfc4514_string() == "CN=risha.local" == cert.issuer.rfc4514_string()
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        assert san.get_values_for_type(x509.DNSName) == ["risha.local"] and len(list(san)) == 1
        bc = cert.extensions.get_extension_for_class(x509.BasicConstraints)
        assert bc.critical and bc.value.ca is False
        assert cert.extensions.get_extension_for_class(x509.KeyUsage).value.digital_signature
        assert list(cert.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value) == [
            ExtendedKeyUsageOID.SERVER_AUTH]
        years = (cert.not_valid_after_utc - cert.not_valid_before_utc).days / 365.25
        assert 20 <= years <= 20.1
    finally:
        rig.cleanup()


def test_fingerprint_for_eye_is_8_groups_of_the_sha256():
    rig = Rig()
    try:
        pem = rig.core.cert_path.read_bytes()
        der = x509.load_pem_x509_certificate(pem).public_bytes(serialization.Encoding.DER)
        full = hashlib.sha256(der).hexdigest().upper()
        eye = certs.fingerprint_for_eye(pem)
        lines = eye.split("\n")
        assert len(lines) == 2 and all(len(l.split(" ")) == 4 for l in lines)
        assert eye.replace("\n", "").replace(" ", "") == full[:32]
    finally:
        rig.cleanup()


def test_page_never_prints_the_fingerprint():
    async def t(rig):
        fp = rig.core.fingerprint_hex
        needles = {fp, fp.lower(), fp[:32], fp[:32].lower(), fp[:4] + " " + fp[4:8], fp[:4].lower() + ":" + fp[4:6]}
        answers = [await Phone(rig).get("/"), await Phone(rig).get("/", query="lang=ar")]
        a = await pair_first(rig)
        await unlock(a)
        from risha_setup.routes import ROUTES
        for r in ROUTES:
            if r.method == "GET":
                answers.append(await a.get(r.path))
                answers.append(await Phone(rig).get(r.path))
        for resp in answers:
            text = resp.raw.decode("utf-8", "replace") + " ".join(v for k, v in resp.headers)
            for n in needles:
                assert n not in text
    scenario(t)


def test_key_file_0600():
    rig = Rig()
    try:
        assert stat.S_IMODE(os.stat(rig.core.key_path).st_mode) == 0o600
        assert stat.S_IMODE(os.stat(rig.core.key_path.parent).st_mode) == 0o700
    finally:
        rig.cleanup()
