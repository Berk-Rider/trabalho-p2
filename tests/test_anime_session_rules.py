from fastapi.testclient import TestClient


def make_catalog(client: TestClient, auth: tuple[str, str], capacity: int = 2) -> tuple[int, int]:
    anime = client.post(
        "/catalog/animes",
        json={"title": "Steins Gate", "studio": "White Fox", "age_rating": 14, "duration_minutes": 90},
        auth=auth,
    ).json()
    room = client.post("/catalog/rooms", json={"name": "Sala Akihabara", "capacity": capacity}, auth=auth).json()
    return anime["id"], room["id"]


def make_fan(client: TestClient, auth: tuple[str, str], nickname: str, age: int = 18) -> int:
    response = client.post(
        "/fans",
        json={"nickname": nickname, "email": f"{nickname}@example.com", "age": age, "affinity_points": 10},
        auth=auth,
    )
    return response.json()["id"]


def make_screening(client: TestClient, auth: tuple[str, str], anime_id: int, room_id: int, hour: int = 18) -> int:
    response = client.post(
        "/screenings",
        json={"anime_id": anime_id, "room_id": room_id, "starts_at": f"2030-07-01T{hour:02d}:00:00"},
        auth=auth,
    )
    return response.json()["id"]


def schedule(client: TestClient, auth: tuple[str, str], screening_id: int) -> None:
    client.post(f"/screenings/{screening_id}/schedule", json={"reason": "curadoria aprovada"}, auth=auth)


def test_auth_is_required(client: TestClient) -> None:
    response = client.get("/catalog/animes")
    assert response.status_code == 401


def test_create_screening_calculates_end_from_anime_duration(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth)
    response = client.post(
        "/screenings",
        json={"anime_id": anime_id, "room_id": room_id, "starts_at": "2030-07-01T18:00:00", "buffer_minutes": 30},
        auth=auth,
    )
    assert response.status_code == 201
    assert response.json()["ends_at"].startswith("2030-07-01T20:00:00")


def test_room_overlap_is_rejected(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth)
    make_screening(client, auth, anime_id, room_id, 18)
    response = client.post(
        "/screenings",
        json={"anime_id": anime_id, "room_id": room_id, "starts_at": "2030-07-01T19:00:00"},
        auth=auth,
    )
    assert response.status_code == 409
    assert response.json()["error"] == "SCREENING_TIME_CONFLICT"


def test_invalid_terminal_transition_is_rejected(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth)
    screening_id = make_screening(client, auth, anime_id, room_id)
    client.post(f"/screenings/{screening_id}/cancel", json={"reason": "obra indisponivel"}, auth=auth)
    response = client.post(f"/screenings/{screening_id}/schedule", json={"reason": "tentar voltar"}, auth=auth)
    assert response.status_code == 409
    assert response.json()["details"]["terminal"] is True


def test_reservation_requires_bookable_screening(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth)
    fan_id = make_fan(client, auth, "makise")
    screening_id = make_screening(client, auth, anime_id, room_id)
    response = client.post("/reservations", json={"screening_id": screening_id, "fan_id": fan_id}, auth=auth)
    assert response.status_code == 409
    assert response.json()["error"] == "SCREENING_NOT_BOOKABLE"


def test_age_rating_blocks_underage_fan(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth)
    fan_id = make_fan(client, auth, "mayuri", age=12)
    screening_id = make_screening(client, auth, anime_id, room_id)
    schedule(client, auth, screening_id)
    response = client.post("/reservations", json={"screening_id": screening_id, "fan_id": fan_id}, auth=auth)
    assert response.status_code == 409
    assert response.json()["error"] == "AGE_RATING_BLOCKED"


def test_capacity_creates_waitlist_when_full(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth, capacity=1)
    first_fan = make_fan(client, auth, "okabe")
    second_fan = make_fan(client, auth, "suzuha")
    screening_id = make_screening(client, auth, anime_id, room_id)
    schedule(client, auth, screening_id)
    first = client.post("/reservations", json={"screening_id": screening_id, "fan_id": first_fan}, auth=auth)
    second = client.post("/reservations", json={"screening_id": screening_id, "fan_id": second_fan}, auth=auth)
    assert first.json()["status"] == "confirmed"
    assert second.json()["status"] == "waitlisted"
    assert second.json()["waitlist_position"] == 1


def test_full_session_without_waitlist_returns_actionable_error(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth, capacity=1)
    first_fan = make_fan(client, auth, "kurisu")
    second_fan = make_fan(client, auth, "daruu")
    screening_id = make_screening(client, auth, anime_id, room_id)
    schedule(client, auth, screening_id)
    client.post("/reservations", json={"screening_id": screening_id, "fan_id": first_fan}, auth=auth)
    response = client.post(
        "/reservations",
        json={"screening_id": screening_id, "fan_id": second_fan, "accept_waitlist": False},
        auth=auth,
    )
    assert response.status_code == 409
    assert response.json()["details"]["available_seats"] == 0


def test_duplicate_active_reservation_is_rejected(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth)
    fan_id = make_fan(client, auth, "rintaro")
    screening_id = make_screening(client, auth, anime_id, room_id)
    schedule(client, auth, screening_id)
    client.post("/reservations", json={"screening_id": screening_id, "fan_id": fan_id}, auth=auth)
    response = client.post("/reservations", json={"screening_id": screening_id, "fan_id": fan_id}, auth=auth)
    assert response.status_code == 409
    assert response.json()["error"] == "DUPLICATE_RESERVATION"


def test_cancel_screening_cancels_reservations_and_frees_capacity(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth)
    fan_id = make_fan(client, auth, "faris")
    screening_id = make_screening(client, auth, anime_id, room_id)
    schedule(client, auth, screening_id)
    client.post("/reservations", json={"screening_id": screening_id, "fan_id": fan_id}, auth=auth)
    client.post(f"/screenings/{screening_id}/cancel", json={"reason": "evento remarcado"}, auth=auth)
    summary = client.get(f"/screenings/{screening_id}", auth=auth).json()
    reservations = client.get("/reservations", params={"screening_id": screening_id}, auth=auth).json()
    assert summary["seats_reserved"] == 0
    assert reservations[0]["status"] == "cancelled"


def test_delete_room_with_active_screening_is_blocked(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth)
    make_screening(client, auth, anime_id, room_id)
    response = client.delete(f"/catalog/rooms/{room_id}", auth=auth)
    assert response.status_code == 409
    assert response.json()["error"] == "ROOM_HAS_ACTIVE_SCREENINGS"


def test_pagination_and_filtering_on_screenings(client: TestClient, auth: tuple[str, str]) -> None:
    anime_id, room_id = make_catalog(client, auth)
    first = make_screening(client, auth, anime_id, room_id, 18)
    schedule(client, auth, first)
    make_screening(client, auth, anime_id, room_id, 21)
    response = client.get("/screenings", params={"status": "scheduled", "limit": 1, "offset": 0}, auth=auth)
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["items"]) == 1
