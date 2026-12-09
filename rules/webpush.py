"""Web Push inside the app (BE-Notifications, IA v3 part I, 9 Dec 2026): no paid service and no push library, only the
`cryptography` package.

- encrypt(): a message for one browser, RFC 8291 (Message Encryption for Web Push) with the "aes128gcm" content coding of
  RFC 8188: one record, the padding delimiter 0x02, no padding. check_vector() proves it on RFC 8291's Appendix A example.
- vapid_header(): the Authorization header of RFC 8292 (VAPID): a JWT signed ES256 with the server's own P-256 key, for the
  push service's origin, and the public key beside it ("vapid t=..., k=...").
- seal() / unseal(): the VAPID private key as kept in the database, sealed (AES-GCM) with a key the app makes in its data
  folder (RIGHTPRICE_DATA), never in the database, the code or a log.
- post(): the request to a push service, with what happened said exactly: refused or taken (the status), a network error
  before anything was sent, or no answer after it was sent (two different outcomes for the 7 AM claim).
- push_host_ok(): only the browsers' own push services are written to (an address a page sends is never fetched otherwise).
"""
import base64
import http.client
import json
import os
import ssl
import struct
import time
import urllib.parse

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hmac import HMAC

RECORD_SIZE = 4096
MAX_PLAIN = RECORD_SIZE - 16 - 1 - 86 - 16      # one record: what fits with the header, the tag and the delimiter (3977 bytes)
# the browsers' push services (Chrome and Edge on Android: FCM; Firefox: Mozilla; Edge and Chrome on Windows: WNS; Safari
# and the iPhone's home-screen app: Apple). Nothing else is ever written to.
PUSH_HOSTS = ("fcm.googleapis.com", "android.googleapis.com", ".push.services.mozilla.com", ".notify.windows.com",
              ".push.apple.com")


def b64u(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64u(text):
    text = "".join(str(text).split())
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _hmac(key, data):
    h = HMAC(key, hashes.SHA256())
    h.update(data)
    return h.finalize()


def _hkdf(salt, ikm, info, length):
    """HKDF-SHA256 (RFC 5869), one block is enough for every length used here (at most 32 bytes)."""
    prk = _hmac(salt, ikm)
    return _hmac(prk, info + b"\x01")[:length]


def public_bytes(key):
    """A P-256 public key as the 65-byte uncompressed point (0x04 || X || Y)."""
    return key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def private_from_bytes(raw):
    return ec.derive_private_key(int.from_bytes(raw, "big"), ec.SECP256R1())


def private_bytes(key):
    return key.private_numbers().private_value.to_bytes(32, "big")


def public_from_bytes(raw):
    """The browser's key, checked to be a point on P-256 (RFC 8291 section 7): ValueError otherwise."""
    if len(raw) != 65 or raw[0] != 4:
        raise ValueError("not an uncompressed P-256 point")
    return ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), raw)


def encrypt(plaintext, ua_public, auth_secret, *, as_private=None, salt=None):
    """The body of a push message to one browser (RFC 8291): its subscription's p256dh key (65 bytes) and auth secret (16
    bytes). as_private and salt are made fresh for every message; the check gives the RFC's own."""
    if len(plaintext) > MAX_PLAIN:
        raise ValueError(f"a push message holds at most {MAX_PLAIN} bytes")
    if len(auth_secret) != 16:
        raise ValueError("the auth secret is 16 bytes")
    ua_key = public_from_bytes(ua_public)
    as_private = as_private or ec.generate_private_key(ec.SECP256R1())
    as_public = public_bytes(as_private.public_key())
    salt = salt or os.urandom(16)
    ecdh_secret = as_private.exchange(ec.ECDH(), ua_key)
    ikm = _hkdf(auth_secret, ecdh_secret, b"WebPush: info\x00" + ua_public + as_public, 32)
    cek = _hkdf(salt, ikm, b"Content-Encoding: aes128gcm\x00", 16)
    nonce = _hkdf(salt, ikm, b"Content-Encoding: nonce\x00", 12)
    header = salt + struct.pack("!IB", RECORD_SIZE, len(as_public)) + as_public
    return header + AESGCM(cek).encrypt(nonce, plaintext + b"\x02", None)


# RFC 8291 Appendix A (and section 5): the inputs and the message the example must give, byte for byte
RFC8291_EXAMPLE = {
    "plaintext": "V2hlbiBJIGdyb3cgdXAsIEkgd2FudCB0byBiZSBhIHdhdGVybWVsb24",
    "as_private": "yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw",
    "as_public": "BP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A8",
    "ua_public": "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4",
    "ua_private": "q1dXpw3UpT5VOmu_cf_v6ih07Aems3njxI-JWgLcM94",
    "salt": "DGv6ra1nlYgDCS1FRnbzlw",
    "auth_secret": "BTBZMqHH6r4Tts7J_aSIgg",
    "ecdh_secret": "kyrL1jIIOHEzg3sM2ZWRHDRB62YACZhhSlknJ672kSs",
    "ikm": "S4lYMb_L0FxCeq0WhDx813KgSYqU26kOyzWUdsXYyrg",
    "cek": "oIhVW04MRdy2XN9CiKLxTg",
    "nonce": "4h_95klXJ5E_qnoN",
    "result": "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_"
              "yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN",
}


def check_vector():
    """RFC 8291's Appendix A example: {step: True/False} for the ECDH secret, IKM, CEK, nonce and the whole message, and
    that the browser's side (decrypt) reads the plaintext back."""
    v = {k: unb64u(x) for k, x in RFC8291_EXAMPLE.items()}
    as_priv, ua_priv = private_from_bytes(v["as_private"]), private_from_bytes(v["ua_private"])
    out = {"as_public": public_bytes(as_priv.public_key()) == v["as_public"],
           "ua_public": public_bytes(ua_priv.public_key()) == v["ua_public"]}
    ecdh = as_priv.exchange(ec.ECDH(), public_from_bytes(v["ua_public"]))
    ikm = _hkdf(v["auth_secret"], ecdh, b"WebPush: info\x00" + v["ua_public"] + v["as_public"], 32)
    out.update(ecdh_secret=ecdh == v["ecdh_secret"], ikm=ikm == v["ikm"],
               cek=_hkdf(v["salt"], ikm, b"Content-Encoding: aes128gcm\x00", 16) == v["cek"],
               nonce=_hkdf(v["salt"], ikm, b"Content-Encoding: nonce\x00", 12) == v["nonce"])
    body = encrypt(v["plaintext"], v["ua_public"], v["auth_secret"], as_private=as_priv, salt=v["salt"])
    out["message"] = body == v["result"]
    out["decrypt"] = decrypt(body, ua_priv, v["auth_secret"]) == v["plaintext"]
    return out


def decrypt(body, ua_private, auth_secret):
    """The browser's side of encrypt(): the plaintext of a one-record aes128gcm message (the checks read the fake push
    service's messages with it)."""
    salt, rs, idlen = body[:16], struct.unpack("!I", body[16:20])[0], body[20]
    as_public = body[21:21 + idlen]
    ua_public = public_bytes(ua_private.public_key())
    ecdh = ua_private.exchange(ec.ECDH(), public_from_bytes(as_public))
    ikm = _hkdf(auth_secret, ecdh, b"WebPush: info\x00" + ua_public + as_public, 32)
    cek = _hkdf(salt, ikm, b"Content-Encoding: aes128gcm\x00", 16)
    nonce = _hkdf(salt, ikm, b"Content-Encoding: nonce\x00", 12)
    plain = AESGCM(cek).decrypt(nonce, body[21 + idlen:], None)
    if rs != RECORD_SIZE:
        raise ValueError("unexpected record size")
    return plain.rstrip(b"\x00")[:-1]


# ------------------------------------------------------------------ VAPID (RFC 8292)
def new_vapid():
    """A fresh VAPID key pair: (private key object)."""
    return ec.generate_private_key(ec.SECP256R1())


def vapid_header(endpoint, private_key, subject, now=None, hours=12):
    """The Authorization header for one push service: a JWT (ES256) for the endpoint's origin, valid `hours` (at most 24,
    RFC 8292), with the server's public key."""
    p = urllib.parse.urlsplit(endpoint)
    claims = {"aud": f"{p.scheme}://{p.netloc}", "exp": int((now if now is not None else time.time()) + hours * 3600), "sub": subject}
    head = b64u(json.dumps({"typ": "JWT", "alg": "ES256"}, separators=(",", ":")).encode())
    body = b64u(json.dumps(claims, separators=(",", ":")).encode())
    der = private_key.sign(f"{head}.{body}".encode(), ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der)
    sig = b64u(r.to_bytes(32, "big") + s.to_bytes(32, "big"))
    return f"vapid t={head}.{body}.{sig}, k={b64u(public_bytes(private_key.public_key()))}"


# ------------------------------------------------------------------ the private key, sealed with the data folder's key
def seal(key32, raw):
    nonce = os.urandom(12)
    return b64u(nonce + AESGCM(key32).encrypt(nonce, raw, b"rightprice-vapid"))


def unseal(key32, text):
    """The raw private key, or None when it cannot be read with this key (the data folder's key was lost or replaced)."""
    try:
        data = unb64u(text)
        return AESGCM(key32).decrypt(data[:12], data[12:], b"rightprice-vapid")
    except Exception:
        return None


# ------------------------------------------------------------------ sending
def push_host_ok(endpoint):
    """Whether an address is a browser push service's (https, a known host, no user or odd port)."""
    try:
        p = urllib.parse.urlsplit(str(endpoint or ""))
        host, port = (p.hostname or "").lower(), p.port
    except ValueError:              # a port that is not a number
        return False
    if p.scheme != "https" or not host or p.username or p.password or (port not in (None, 443)) or len(str(endpoint)) > 1000:
        return False
    return any(host == h or (h.startswith(".") and host.endswith(h)) for h in PUSH_HOSTS)


class Outcome(dict):
    """What one request to a push service gave: kind is 'answer' (status, the push service's words), 'before' (nothing
    was sent: the connection could not be made) or 'after' (sent, no answer: a timeout or the connection dropped)."""


def post(endpoint, headers, body, timeout=15.0):
    """POST to a push service. Never raises: an Outcome."""
    p = urllib.parse.urlsplit(endpoint)
    path = (p.path or "/") + (f"?{p.query}" if p.query else "")
    conn = http.client.HTTPSConnection(p.hostname, p.port or 443, timeout=timeout, context=ssl.create_default_context())
    try:
        try:
            conn.connect()
        except Exception as e:      # DNS, refused, TLS: nothing reached the push service
            return Outcome(kind="before", status=None, error=type(e).__name__)
        try:
            conn.request("POST", path, body=body, headers=dict(headers, **{"Content-Length": str(len(body))}))
            res = conn.getresponse()
            return Outcome(kind="answer", status=res.status, text=res.read(500).decode("utf8", "replace"))
        except Exception as e:      # sent (or partly): the push service may have it
            return Outcome(kind="after", status=None, error=type(e).__name__)
    finally:
        conn.close()
