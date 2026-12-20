"""Runnable in-process walkthrough of the Hotel Room Operations Service."""

from __future__ import annotations

from .config import OpsConfig
from .models import Role
from .wsgi_app import create_app


def run_demo() -> None:
    epoch = [1_750_000_000]
    mono = [1000.0]
    cfg = OpsConfig(
        env="production",
        db_path=":memory:",
        signing_secret="capstone-hotel-ops-secret-2026!",
        rate_limit_capacity=20,
    )
    app = create_app(
        cfg, epoch_clock=lambda: epoch[0], monotonic_clock=lambda: mono[0]
    )
    try:
        app.service.register_user(
            "guest_hana", "hana@hotel.jp", Role.GUEST, "Sakura2026!"
        )
        app.service.register_user(
            "guest_kenji", "kenji@hotel.jp", Role.GUEST, "Bamboo2026!"
        )
        app.service.register_user(
            "staff_mei", "mei@hotel.jp", Role.STAFF, "FrontDesk#9"
        )
        app.service.seed_room("301", "Kyoto Deluxe Twin", 18_500)
        app.service.seed_room("402", "Arashiyama Suite", 32_000)

        hana_tok = app.dispatch(
            "POST",
            "/v1/auth/login",
            json_body={"email": "hana@hotel.jp", "password": "Sakura2026!"},
        ).json()["access_token"]
        kenji_tok = app.dispatch(
            "POST",
            "/v1/auth/login",
            json_body={"email": "kenji@hotel.jp", "password": "Bamboo2026!"},
        ).json()["access_token"]

        r_miss = app.dispatch("GET", "/v1/rooms/301")
        r_hit = app.dispatch("GET", "/v1/rooms/301")
        counters = app.metrics.snapshot()["counters"]
        hits = (
            counters["room_cache_hits_total"]
            if isinstance(counters, dict)
            else 0
        )
        print(
            f"GET /v1/rooms/301 -> {r_miss.status_code} "
            f"(¥{r_hit.json()['rate_yen']:,}, cache_hits={hits})"
        )

        # Idempotent booking creation + exact replay
        create_1 = app.dispatch(
            "POST",
            "/v1/bookings",
            headers={
                "Authorization": f"Bearer {hana_tok}",
                "Idempotency-Key": "idem-hana-001",
            },
            json_body={
                "room_id": "301",
                "check_in": "2026-07-10",
                "check_out": "2026-07-13",
                "notes": "Late check-in",
            },
        )
        create_2 = app.dispatch(
            "POST",
            "/v1/bookings",
            headers={
                "Authorization": f"Bearer {hana_tok}",
                "Idempotency-Key": "idem-hana-001",
            },
            json_body={
                "room_id": "301",
                "check_in": "2026-07-10",
                "check_out": "2026-07-13",
                "notes": "Late check-in",
            },
        )
        booking_id = str(create_1.json()["booking_id"])
        print(
            f"POST /v1/bookings -> {create_1.status_code} "
            f"(id={booking_id}, replay_same="
            f"{create_2.json()['booking_id'] == booking_id}, "
            f"replay_hdr={create_2.headers['X-Idempotent-Replay']})"
        )

        # Overlap guard -> 409 Conflict
        overlap = app.dispatch(
            "POST",
            "/v1/bookings",
            headers={"Authorization": f"Bearer {kenji_tok}"},
            json_body={
                "room_id": "301",
                "check_in": "2026-07-12",
                "check_out": "2026-07-15",
            },
        )
        print(
            f"Overlap POST /v1/bookings -> {overlap.status_code} "
            f"({overlap.json()['title']})"
        )

        # IDOR protection -> 403 Forbidden
        idor = app.dispatch(
            "GET",
            f"/v1/bookings/{booking_id}",
            headers={"Authorization": f"Bearer {kenji_tok}"},
        )
        print(
            f"IDOR GET /v1/bookings/{booking_id} -> {idor.status_code} "
            f"({idor.json()['title']})"
        )

        # Health probes
        hz = app.dispatch("GET", "/healthz")
        rz = app.dispatch("GET", "/readyz")
        print(
            f"Probes -> /healthz={hz.status_code} ({hz.json()['status']}), "
            f"/readyz={rz.status_code} ({rz.json()['status']})"
        )
    finally:
        app.close()


if __name__ == "__main__":
    run_demo()
