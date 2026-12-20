"""Pytest verification suite for Book 3, Chapter 12."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH12_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH12_DIR / "project"
EXAMPLES_DIR = CH12_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


sec = load_module(PROJECT_DIR / "auth_security.py", "b03_c12_auth_security")
m1 = load_module(PROJECT_DIR / "m1_scrypt_passwords.py", "b03_c12_m1")
m2 = load_module(PROJECT_DIR / "m2_signed_tokens.py", "b03_c12_m2")
m3 = load_module(PROJECT_DIR / "m3_rbac_and_ownership.py", "b03_c12_m3")
ex_scrypt = load_module(
    EXAMPLES_DIR / "scrypt_password_demo.py", "b03_c12_ex_scrypt"
)
ex_tok = load_module(
    EXAMPLES_DIR / "signed_token_pipeline.py", "b03_c12_ex_tok"
)
ex_rbac = load_module(
    EXAMPLES_DIR / "rbac_ownership_guard.py", "b03_c12_ex_rbac"
)
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "idor_and_unsafe_auth_bug.py",
    "b03_c12_ex_bug",
)


def test_scrypt_salting_and_verification() -> None:
    hasher = sec.PasswordHasher()
    h1 = hasher.hash_password("KyotoNight!2026")
    h2 = hasher.hash_password("KyotoNight!2026")
    assert h1 != h2
    assert hasher.verify_password("KyotoNight!2026", h1) is True
    assert hasher.verify_password("WrongPassword!", h1) is False
    assert hasher.verify_password("KyotoNight!2026", "corrupt") is False

    with pytest.raises(ValueError, match="at least 8"):
        hasher.hash_password("short")


def test_signed_token_lifecycle_tamper_expiry_and_revocation() -> None:
    now = [1_700_000_000]
    svc = sec.SignedTokenService(
        b"super-secret-signing-key-256bit!",
        default_ttl_s=120,
        clock=lambda: now[0],
    )
    token = svc.issue("guest_hana", sec.Role.GUEST)
    claims = svc.verify(token)
    assert claims.subject == "guest_hana"
    assert claims.role is sec.Role.GUEST

    # Tamper payload while preserving original signature -> 401
    head, body, sig = token.split(".")
    tampered = f"{head}.{body[:-2]}AA.{sig}"
    with pytest.raises(sec.AuthenticationError, match="signature"):
        svc.verify(tampered)

    # Revoke token -> 401
    svc.revoke(claims.token_id)
    with pytest.raises(sec.AuthenticationError, match="revoked"):
        svc.verify(token)

    # Issue a fresh token and advance clock past exp -> 401
    fresh = svc.issue("guest_hana", sec.Role.GUEST, ttl_s=30)
    now[0] += 30
    with pytest.raises(sec.AuthenticationError, match="expired"):
        svc.verify(fresh)


def test_rbac_and_idor_ownership_matrix() -> None:
    now = [1_700_000_000]
    creds = sec.CredentialStore()
    creds.register(
        "guest_hana", "hana@hotel.jp", sec.Role.GUEST, "Sakura2026!"
    )
    creds.register(
        "guest_kenji", "kenji@hotel.jp", sec.Role.GUEST, "Bamboo2026!"
    )
    creds.register("staff_mei", "mei@hotel.jp", sec.Role.STAFF, "FrontDesk#9")
    creds.register(
        "admin_ren", "ren@hotel.jp", sec.Role.ADMIN, "AdminVault#9"
    )

    tokens = sec.SignedTokenService(
        b"hotel-ops-master-signing-key-32b",
        clock=lambda: now[0],
    )
    gw = sec.AuthGateway(creds, tokens)

    hana_tok = gw.login("hana@hotel.jp", "Sakura2026!")
    staff_tok = gw.login("mei@hotel.jp", "FrontDesk#9")
    admin_tok = gw.login("ren@hotel.jp", "AdminVault#9")

    bk_hana = sec.BookingResource("bk_101", "guest_hana", "301")
    bk_kenji = sec.BookingResource("bk_102", "guest_kenji", "402")

    # Guest can access own booking
    assert (
        gw.authorize_request(
            hana_tok, sec.Action.READ_BOOKING, bk_hana
        ).subject
        == "guest_hana"
    )
    # Guest blocked from another guest's booking (IDOR/BOLA)
    with pytest.raises(sec.AuthorizationError, match="does not own"):
        gw.authorize_request(hana_tok, sec.Action.CANCEL_BOOKING, bk_kenji)
    # Guest cannot list all bookings
    with pytest.raises(sec.AuthorizationError, match="cannot perform"):
        gw.authorize_request(hana_tok, sec.Action.LIST_ALL_BOOKINGS)

    # Staff can cancel any booking and list all, but cannot purge
    gw.authorize_request(staff_tok, sec.Action.CANCEL_BOOKING, bk_kenji)
    gw.authorize_request(staff_tok, sec.Action.LIST_ALL_BOOKINGS)
    with pytest.raises(sec.AuthorizationError, match="cannot perform"):
        gw.authorize_request(staff_tok, sec.Action.PURGE_BOOKING, bk_kenji)

    # Admin can purge
    gw.authorize_request(admin_tok, sec.Action.PURGE_BOOKING, bk_kenji)


def test_examples_and_milestones() -> None:
    digest = ex_scrypt.hash_password("KyotoNight!2026")
    assert ex_scrypt.verify_password("KyotoNight!2026", digest) is True

    key = b"hotel-ops-signing-secret-v1"
    tok = ex_tok.issue_token("u1", "guest", key, ttl_seconds=60, now=1000)
    assert ex_tok.verify_token(tok, key, now=1050)["sub"] == "u1"

    bk = ex_rbac.Booking("bk_1", "u1", "301")
    assert (
        ex_rbac.can_access_booking(
            ex_rbac.Principal("u1", ex_rbac.Role.GUEST), "read", bk
        )
        is True
    )
    assert (
        ex_rbac.can_access_booking(
            ex_rbac.Principal("u2", ex_rbac.Role.GUEST), "read", bk
        )
        is False
    )

    store1 = m1.CredentialStore()
    store1.register("u1", "u1@example.jp", "guest", "StrongPass1!")
    assert store1.authenticate("u1@example.jp", "StrongPass1!") is not None

    svc2 = m2.SignedTokenService(
        b"milestone-2-signing-key-123456", clock=lambda: 500
    )
    t2 = svc2.issue("u1", "staff", ttl_s=60)
    assert svc2.verify(t2).role == "staff"

    pol3 = m3.AuthorizationPolicy()
    pol3.authorize(
        m3.Actor("u1", m3.Role.GUEST),
        m3.Action.READ_BOOKING,
        m3.BookingResource("b1", "u1", "101"),
    )


def test_debugging_lab_idor_and_unsafe_comparison() -> None:
    with pytest.raises(AssertionError, match="IDOR vulnerability"):
        ex_bug.trigger_idor_bug()
    with pytest.raises(AssertionError, match="Timing side-channel bug"):
        ex_bug.trigger_unsafe_compare_bug()
