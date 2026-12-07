#!/usr/bin/env python3
"""
ration_api.py — Flask API: Aadhaar → Ration Card → Full Details
Single endpoint. GET only.

Run:
    pip install requests pycryptodome cryptography flask
    python ration_api.py

Endpoint:
    GET /api?aadhaar=427333287607
    GET /health
"""

import json
import time
import base64
import random
import string
import hashlib
import uuid
import os
from datetime import datetime, timezone

import requests
from flask import Flask, request, jsonify

from Crypto.Cipher import AES as AES_NIC
from Crypto.Util.Padding import pad as pad_nic

from cryptography.hazmat.primitives import hashes, padding as umang_padding
from cryptography.hazmat.primitives.asymmetric import padding as rsa_padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.serialization import load_pem_private_key


# ============================================================
#  CONSTANTS
# ============================================================
NIC_URL     = "https://meraration.nic.in/onorc/v1/verifyAadharNumber"
NIC_API_KEY = "1a7a78f970a7a6d0a5042aebc0fbf4a67c999a87c9fde871b17017c82b477396"
NIC_AES_KEY = bytes.fromhex("64ca098b0a8481987615e69b0f8d43ef")
NIC_AES_IV  = bytes.fromhex("6e696340696d70647323646564757030")

UMANG_URL            = "https://apigw.umangapp.in/onorcApi/ws1/getrationcard"
LOGIN_URL            = "https://apigw.umangapp.in/core-profile/ws1/lgv1"
UMANG_X_API_KEY      = "VKE9PnbY5k1ZYapR5PyYQ33I26sXTX569Ed7eqyg"
CHECKSUM_SALT        = "R%d&Wst676#(Na"
XREQUEST_CONTROL_KEY = "$f%GY#JX^9H@"

MOBILE_NO = "6207532654"
MPIN_HASH = "e4a3c01ce5baf55203fbbd98e6faa2c65f946219c1ee4601164c015c5fd46a2a"

UMANG_PRIVATE_KEY_PEM = """-----BEGIN PRIVATE KEY-----
MIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQCumCZKoi//fNgD
Gg0r/p4uqN4EQcWyIYkKJrnB1C6ELDnhx6DoTIpzmY+uQScrsJiBsnFJA7fsdudY
hE4w3qRFCrFrWRkUVL7FA9n3Pgaz6ePKlfwc0pyx7b+RvBshfjLyRwIQ1VU5XxRE
rz7OcSy439QLMle/Y+DQogjmh9vzAC9g1eRnjgOFxafLE7omiFu4y+m3T3o0GR2r
yVa1GtqmkvceqlMbgV3kfi/1vt8PysCEEHxwBuIzafIHPnVUOi9L9JmF4h6YqPAY
sYwOIx41xAavI5NkBJf6PF7r02gVH1tDz7mM3/zzHmTndTNXx6f4dEptiOBQnNk5
V+7d8v9ZAgMBAAECggEActY8iWZ4L5GL+y5Nb5x/qq0DqsUgJXQNURH7qFPJbMIy
KCFH4sNFZZehe7n666+x/8zA2oeJmAz1SbFsRJSMc6T+4V6vMkIzYB6SZR71Ba1X
WM6iDsswqY95K4AQUE1TcSvnXe8TqTKygCLMKrkh80+1hs/MC2TEYDXTqN2/e+qO
Bq6/RQ4A7E+Qd1R6/mFEHZJfmvMVl0lBmowHk060/JAgeSxE5VPnP2pQXad21w/n
BtSoQDOKpAzbcSIgn4vLavtUlS87XYQ8bq3Mc4sPQe9RZ9o89aQrau0SmdgNeGYV
i0tWhP2lm3b8C3XcgDQi6LwnZpzwCo9m5fEcJM4IyQKBgQD//t26TkBC2h4trvbO
ID2SN2hPiBySxjb3Eoaiy58ryF/d4Im56Xf61ksuy0od52vgNzW03As6vPjTJpqy
/EeJrOZHLdZSOiFZzqcgXUcir2O6gM/WIU/0x/Ge7nnp0DfwTYgTNzpJA+csR9aD
FhOu9e+xogJ0lV4eCEBjjC+Q+wKBgQCumOxDZkaH9uuXSbrGTsrEMO0439oLM+Er
6L+Pdpy8qY0Q5ZYp2C1ZZBz8DwH6NwwKY/JcvrVVS5D90mmqsm39ubeIrmv7C04T
WBQqYRp9dgRkUkVo9BGM6EqA2q/D2JT/sr/72h5FEsMblHSVEXbCo/QLYvCglxSs
7jhx5tDIuwKBgQC/W2epJWc50cvvQDNzP3xm+Q37LXaWbJ6Xr/x+YpFX7A9lTrwF
AbVTBq7qisGbeusTjpGR4U5vmOSzCc9n7dcX3evA102254cYl7YsJi3PiqWUu0cg
/IPFKVS/BeqR0biO45XNL2JdRBKg8g4yrOUHywVilgUZ2rGg53AiOZ8w0wKBgQCp
by/AjI0fvwiLrXo6nhX55H0hd2LTAkqe4OSdJX8fOu7xmctq2iXQHO5f0XSazDa8
EpgNVukEWCvhlgMDKtrAoiyw0ItreWIQNaaEJe2eGRxT+t7u5gPuGTLL7u0pApI9
vcq/bsF3SKjcp+mnC+aTJqZbMm3Pei4PT7KpHlQ4pwKBgDeLXCwO6cCa+4nV4t5k
tCEzQPiu/yEMAL0hf3RwPr7WuckwyHm3cUt7DFCEf6+bJj+hpxVXGcdgVxDZjyh4
s8YE8AAd+2iv8I61gF475KAOOMbkt21TzTI0y2R2BN3JvB1iTmf6CkV6C82b4UEL
lKjEOX342756ZWQbhB8Yld1T
-----END PRIVATE KEY-----"""

UMANG_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "x-api-key": UMANG_X_API_KEY,
    "deptid": "317", "srvid": "1519", "subsid": "0", "subsid2": "0",
    "formtrkr": "0", "tenantid": "",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36",
    "Origin": "https://web.umang.gov.in",
    "Referer": "https://web.umang.gov.in/",
    "x-requested-with": "mark.via.gp",
}

TIMEOUT = 40

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


# ============================================================
#  NIC AES
# ============================================================
def nic_encrypt(uid: str) -> str:
    cipher = AES_NIC.new(NIC_AES_KEY, AES_NIC.MODE_CBC, NIC_AES_IV)
    ct = cipher.encrypt(pad_nic(uid.encode(), AES_NIC.block_size))
    return base64.b64encode(base64.b64encode(ct)).decode()


# ============================================================
#  UMANG RSA+AES
# ============================================================
_umang_private_key = None

def _get_private_key():
    global _umang_private_key
    if _umang_private_key is None:
        _umang_private_key = load_pem_private_key(
            UMANG_PRIVATE_KEY_PEM.encode(), password=None, backend=default_backend()
        )
    return _umang_private_key

def _get_public_key():
    return _get_private_key().public_key()

def umang_encrypt(plaintext: str) -> str:
    aes_key = os.urandom(32)
    iv = os.urandom(16)
    padder = umang_padding.PKCS7(128).padder()
    padded = padder.update(plaintext.encode()) + padder.finalize()
    enc = Cipher(algorithms.AES(aes_key), modes.CBC(iv), backend=default_backend()).encryptor()
    encrypted = enc.update(padded) + enc.finalize()
    pub = _get_public_key()
    oaep = rsa_padding.OAEP(mgf=rsa_padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
    enc_key = pub.encrypt(aes_key, oaep)
    enc_iv  = pub.encrypt(iv, oaep)
    return f"{base64.b64encode(enc_key).decode()}:{base64.b64encode(enc_iv).decode()}:{base64.b64encode(encrypted).decode()}"

def umang_decrypt(encrypted_str: str) -> str:
    parts = encrypted_str.split(":")
    if len(parts) != 3:
        raise ValueError(f"invalid encrypted format, got {len(parts)} parts")
    key = _get_private_key()
    oaep = rsa_padding.OAEP(mgf=rsa_padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
    aes_key = key.decrypt(base64.b64decode(parts[0]), oaep)
    iv      = key.decrypt(base64.b64decode(parts[1]), oaep)
    dec = Cipher(algorithms.AES(aes_key), modes.CBC(iv), backend=default_backend()).decryptor()
    decrypted = dec.update(base64.b64decode(parts[2])) + dec.finalize()
    unpadder = umang_padding.PKCS7(128).unpadder()
    return (unpadder.update(decrypted) + unpadder.finalize()).decode()


# ============================================================
#  UMANG LOGIN
# ============================================================
def _get_tstamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")

def _x_request_value(payload_json: str) -> str:
    return hashlib.md5(f"{payload_json}|{CHECKSUM_SALT}".encode()).hexdigest()

def _x_request_control(tstamp: str) -> str:
    return hashlib.sha256(f"|{tstamp}|{XREQUEST_CONTROL_KEY}|".encode()).hexdigest()

def _login_headers(payload_json: str) -> dict:
    tstamp = _get_tstamp()
    return {
        "Content-Type": "text/plain",
        "Accept": "text/plain",
        "X-REQUEST-VALUE":   _x_request_value(payload_json),
        "X-REQUEST-CONTROL": _x_request_control(tstamp),
        "X-REQUEST-TSTAMP":  tstamp,
        "x-api-key":         UMANG_X_API_KEY,
        "User-Agent": "Mozilla/5.0 (Linux; Android 15; 2312FRAFDI Build/AP3A.240905.015.A2) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.7871.46 Mobile Safari/537.36",
        "Origin":  "https://web.umang.gov.in",
        "Referer": "https://web.umang.gov.in/",
        "x-requested-with": "mark.via.gp",
    }

def do_login() -> dict:
    payload = {
        "tkn": None, "hmd": "Android", "os": "", "mcc": "", "imei": "",
        "pkg": "", "clid": "", "lat": "", "lon": "", "hmk": "Chrome", "ver": "",
        "mnc": "", "acc": "", "lac": "", "peml": "", "did": "", "imsi": "",
        "mod": "web", "lang": "en", "rot": "", "ccode": "", "node": None,
        "type": "mobm", "mno": MOBILE_NO, "lid": MPIN_HASH,
    }
    pj = json.dumps(payload, separators=(",", ":"))
    resp = requests.post(LOGIN_URL, data=umang_encrypt(pj), headers=_login_headers(pj), timeout=TIMEOUT)
    if resp.status_code != 200:
        raise RuntimeError(f"login HTTP {resp.status_code}: {resp.text[:300]}")
    return json.loads(umang_decrypt(resp.text))

def get_token_and_uid() -> tuple:
    res = do_login()
    if res.get("rs", "").upper() != "S":
        raise RuntimeError(f"login rejected: {res.get('rc')} — {res.get('rd')}")
    return res["pd"]["tkn"], res["pd"]["generalpd"]["uid"]


# ============================================================
#  STEP 1: Aadhaar → Ration card
# ============================================================
def _r_imei(): return "".join(random.choices(string.digits, k=15))
def _r_dev():  return "android-" + "".join(random.choices("abcdef0123456789", k=16))
def _r_ua():   return random.choice([
    "Dart/3.5 (dart:io)", "Dart/3.6 (dart:io)", "Dart/3.4 (dart:io)",
    "okhttp/4.12.0", "Dalvik/2.1.0 (Linux; Android 14; Pixel 8 Pro)",
])

def step1_nic(aadhaar: str) -> dict:
    headers = {
        "User-Agent": _r_ua(), "Accept": "application/json",
        "Accept-Encoding": "gzip", "Content-Type": "application/json",
        "language": "en", "userid": "", "authorization": "Bearer",
        "key": NIC_API_KEY, "imeiNo": _r_imei(), "deviceId": _r_dev(),
    }
    payload = {"aadharNumber": nic_encrypt(aadhaar), "forceUpdate": ""}
    resp = requests.post(NIC_URL, data=json.dumps(payload), headers=headers, timeout=20)
    data = resp.json()
    return {
        "success": bool(data.get("success")),
        "rationCardNumber": (data.get("data") or {}).get("rationCardNumber"),
        "txnId": (data.get("data") or {}).get("txnId"),
        "message": data.get("message", ""),
    }


# ============================================================
#  STEP 2: Ration card → Full details
# ============================================================
def step2_umang(ration_card_number: str, token: str, uid: str) -> dict:
    req_body = {
        "id": str(ration_card_number),
        "userName": "umang",
        "idType": "R",
        "token": "Um@93259@",
        "sessionId": str(int(time.time() * 1000)) + uuid.uuid4().hex[:8],
        "tkn": token,
        "trkr": "213132", "lang": "en", "lat": "21", "lon": "90",
        "lac": "90", "usag": "90", "apitrkr": "123234",
        "usrid": uid, "mode": "web", "pltfrm": "web", "did": "123234",
        "deptid": "317", "formtrkr": "0",
        "srvid": "1519", "subsid": "0", "subsid2": "0",
    }
    body = umang_encrypt(json.dumps(req_body))
    resp = requests.post(UMANG_URL, data=body, headers=UMANG_HEADERS, timeout=TIMEOUT)
    if resp.status_code != 200:
        return {"success": False, "message": f"umang HTTP {resp.status_code}", "raw": resp.text[:400]}
    decrypted = umang_decrypt(resp.text)
    data = json.loads(decrypted)
    inner = data.get("data", data)
    return {
        "success": True,
        "headOfFamily": inner.get("headOfFamily") or inner.get("hofName") or inner.get("name"),
        "cardType":     inner.get("cardType") or inner.get("type"),
        "state":        inner.get("state") or inner.get("stateName"),
        "district":     inner.get("district") or inner.get("districtName"),
        "block":        inner.get("block") or inner.get("taluka") or inner.get("tehsil"),
        "village":      inner.get("village") or inner.get("ward"),
        "fpsId":        inner.get("fpsId") or inner.get("fpsCode") or inner.get("shopNo"),
        "fpsName":      inner.get("fpsName") or inner.get("shopName") or inner.get("dealerName"),
        "familyMembers": inner.get("familyMembers") or inner.get("members") or inner.get("memberList") or [],
        "entitlement":   inner.get("entitlements") or inner.get("monthlyQuota") or inner.get("entitlement") or {},
        "lastTransaction": inner.get("lastTransaction") or inner.get("lastTxnDate"),
        "raw": data,
    }


# ============================================================
#  ROUTES
# ============================================================
@app.route("/", methods=["GET"])
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "Aadhaar → Ration Details API",
        "endpoint": "/api?aadhaar=XXXXXXXXXXXX",
    })


@app.route("/api", methods=["GET"])
def api_lookup():
    aadhaar = (request.args.get("aadhaar") or "").strip()
    if not (aadhaar.isdigit() and len(aadhaar) == 12):
        return jsonify({
            "success": False,
            "message": "12-digit aadhaar required. Example: /api?aadhaar=427333287607",
        }), 400

    masked = aadhaar[:3] + "****" + aadhaar[-2:]

    # login
    try:
        token, uid = get_token_and_uid()
    except Exception as e:
        return jsonify({
            "success": False,
            "aadhaar": masked,
            "message": f"login failed: {e}",
        }), 502

    # step 1
    try:
        s1 = step1_nic(aadhaar)
    except Exception as e:
        return jsonify({
            "success": False,
            "aadhaar": masked,
            "message": f"step1 error: {e}",
        }), 502

    if not s1.get("success") or not s1.get("rationCardNumber"):
        return jsonify({
            "success": False,
            "aadhaar": masked,
            "step1": s1,
            "message": s1.get("message") or "aadhaar verification failed",
        }), 502

    # step 2
    try:
        s2 = step2_umang(s1["rationCardNumber"], token, uid)
    except Exception as e:
        return jsonify({
            "success": False,
            "aadhaar": masked,
            "rationCardNumber": s1["rationCardNumber"],
            "step1": s1,
            "message": f"step2 error: {e}",
        }), 502

    if not s2.get("success"):
        return jsonify({
            "success": False,
            "aadhaar": masked,
            "rationCardNumber": s1["rationCardNumber"],
            "step1": s1,
            "step2": s2,
            "message": s2.get("message"),
        }), 502

    return jsonify({
        "success": True,
        "aadhaar": masked,
        "rationCardNumber": s1["rationCardNumber"],
        "txnId": s1.get("txnId"),
        "headOfFamily": s2.get("headOfFamily"),
        "cardType": s2.get("cardType"),
        "state": s2.get("state"),
        "district": s2.get("district"),
        "block": s2.get("block"),
        "village": s2.get("village"),
        "fpsId": s2.get("fpsId"),
        "fpsName": s2.get("fpsName"),
        "familyMembers": s2.get("familyMembers", []),
        "familyCount": len(s2.get("familyMembers") or []),
        "entitlement": s2.get("entitlement", {}),
        "lastTransaction": s2.get("lastTransaction"),
        "raw": s2.get("raw"),
    })


# ============================================================
#  MAIN
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("  Ration API — Flask")
    print("  GET /api?aadhaar=427333287607")
    print("  http://0.0.0.0:5000")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=False)