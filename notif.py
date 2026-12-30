"""Notifications de l'app de suivi (Web Push). Aucun service tiers, aucun secret de plus.

La clé d'envoi est dérivée de la clé Alpaca (à sens unique) : si la clé Alpaca change, il faut réactiver les notifications dans l'app.
L'app chiffre son abonnement pour cette clé et le remet par une demande (issue) « Abonnement notifications … » ; seules celles du
propriétaire du dépôt sont acceptées. Les abonnements sont gardés chiffrés sur la branche `donnees`.
Genres : bugs (toujours), mois (perf du mois), ordres (chaque ordre exécuté).
"""
import base64
import hashlib
import hmac
import json
import logging
import os
import re
from urllib.parse import urlparse

import suivi

log = logging.getLogger("Notif")
INFO = b"us-trading-bot abonnement v1"
HOTES = ("push.apple.com", "fcm.googleapis.com", "push.services.mozilla.com", "notify.windows.com")
CONTACT = "mailto:keujaa-png@users.noreply.github.com"
ORDRE_P256 = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
b64 = lambda b: base64.urlsafe_b64encode(b).decode().rstrip("=")
unb64 = lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _derive(usage: bytes) -> bytes:
    return hmac.new(os.environ["ALPACA_SECRET_KEY"].encode(), b"us-trading-bot " + usage, hashlib.sha256).digest()


def _privee():
    from cryptography.hazmat.primitives.asymmetric import ec
    d = int.from_bytes(hashlib.sha512(_derive(b"notifications v1")).digest(), "big") % (ORDRE_P256 - 1) + 1
    return ec.derive_private_key(d, ec.SECP256R1()), b64(d.to_bytes(32, "big"))


def cle_publique() -> str:
    from cryptography.hazmat.primitives import serialization as s
    return b64(_privee()[0].public_key().public_bytes(s.Encoding.X962, s.PublicFormat.UncompressedPoint))


def ouvrir(texte: str) -> dict:
    """Abonnement chiffré par l'app : clé éphémère (65 octets), iv (12), AES-GCM."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    brut = unb64(re.search(r"[A-Za-z0-9_-]{200,}", texte or "").group(0))
    secret = _privee()[0].exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), brut[:65]))
    cle = HKDF(hashes.SHA256(), 32, salt=brut[:65], info=INFO).derive(secret)
    a = json.loads(AESGCM(cle).decrypt(brut[65:77], brut[77:], None)); u = urlparse(a["endpoint"])
    if u.scheme != "https" or not any(u.hostname == h or u.hostname.endswith("." + h) for h in HOTES):
        raise ValueError("adresse d'envoi refusée")
    return {"endpoint": a["endpoint"], "keys": {"p256dh": a["keys"]["p256dh"], "auth": a["keys"]["auth"]},
            "genres": [g for g in ("bugs", "mois", "ordres") if g == "bugs" or g in a.get("genres", [])]}


def abonnes() -> list:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    r = suivi._gh("GET", "contents/abonnes.bin?ref=donnees")
    if r.status_code == 404:
        return []
    r.raise_for_status()
    r = suivi._gh("GET", f"git/blobs/{r.json()['sha']}"); r.raise_for_status()      # « contents » prend parfois ce fichier chiffré pour du texte et l'abîme
    b = base64.b64decode(r.json()["content"])
    return json.loads(AESGCM(_derive(b"abonnes v1")).decrypt(b[:12], b[12:], None))


def _garder(liste: list):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    suivi.deposer("abonnes.bin", iv + AESGCM(_derive(b"abonnes v1")).encrypt(iv, json.dumps(liste).encode(), None), "Abonnements de l'app")


def envoyer(genre: str, titre: str, corps: str, vers: str = "./", seulement=None) -> int:
    """Renvoie le nombre d'appareils prévenus. Ne lève jamais d'erreur : une notification ratée ne doit pas gêner les robots."""
    if not os.getenv("GH_TOKEN"):
        return 0
    try:
        from pywebpush import WebPushException, webpush
        liste, perdus, n = seulement or abonnes(), [], 0
        cle = _privee()[1]
        for a in liste:
            if genre not in a["genres"]:
                continue
            try:
                webpush({"endpoint": a["endpoint"], "keys": a["keys"]}, json.dumps({"title": titre, "body": corps[:900], "url": vers}), vapid_private_key=cle,
                        vapid_claims={"sub": CONTACT}, ttl=43200, headers={"Urgency": "high" if genre == "bugs" else "normal"}, timeout=15)
                n += 1
            except WebPushException as e:
                if e.response is not None and e.response.status_code in (404, 410):
                    perdus.append(a["endpoint"])        # app supprimée ou notifications coupées
                log.warning(f"Notification non remise ({getattr(e.response, 'status_code', '?')}).")
        if perdus and not seulement:
            _garder([a for a in liste if a["endpoint"] not in perdus])
        return n
    except Exception as e:
        log.warning(f"Notifications indisponibles : {type(e).__name__}")
        return 0


def demandes() -> int:
    """Traite les abonnements demandés depuis l'app."""
    r = suivi._gh("GET", "issues?state=open&per_page=50"); r.raise_for_status()
    proprietaire, n = suivi.DEPOT.split("/")[0].lower(), 0
    for i in r.json():
        if not i["title"].startswith("Abonnement notifications") or "pull_request" in i or i["user"]["login"].lower() != proprietaire:
            continue
        try:
            a = ouvrir(i["body"])
            if not envoyer("bugs", "Notifications activées", "Je te préviens ici dès qu'un robot a un problème.", seulement=[a]):
                raise ValueError("notification de bienvenue non remise")
            _garder([x for x in abonnes() if x["endpoint"] != a["endpoint"]] + [a])
            suivi._gh("PATCH", f"issues/{i['number']}", state="closed", state_reason="completed"); n += 1
        except Exception as e:
            log.warning(f"Abonnement refusé : {type(e).__name__} {e}")
            suivi._gh("PATCH", f"issues/{i['number']}", state="closed", state_reason="not_planned")
    return n
