import pytest
from faker import Faker

from api.models import Booking, CreateBookingResponse

fake = Faker()


def test_create_booking_returns_sent_data(client, booking_body, auth_token):
    response = client.create_booking(booking_body)
    assert response.status_code == 200, response.text

    data = response.json()
    booking_id = data["bookingid"]
    try:
        created = CreateBookingResponse.model_validate(data)
        assert created.booking.model_dump() == booking_body
    finally:
        delete_response = client.delete_booking(booking_id, token=auth_token)
        delete_response.raise_for_status()


@pytest.mark.smoke
def test_get_bookings_returns_list(client):
    response = client.get_bookings()

    assert response.status_code == 200, response.text
    assert isinstance(response.json(), list)


@pytest.mark.smoke
def test_auth_with_valid_credentials_returns_token(credentials, client):
    response = client.auth(credentials)

    assert response.status_code == 200, response.text

    data = response.json()
    assert "token" in data, data

    assert isinstance(data["token"], str)
    assert len(data["token"]) > 0


@pytest.mark.smoke
def test_create_booking_can_be_read_back(created_booking, booking_body, client):
    booking_id = created_booking
    response = client.get_booking(booking_id)
    assert response.status_code == 200, response.text

    read_back = Booking.model_validate(response.json())
    assert read_back.model_dump() == booking_body


@pytest.mark.xfail(reason="BUG-1: returns 200 instead of 401",
                   strict=True,
                   raises=AssertionError
                   )
@pytest.mark.parametrize("field, value", [
    ("username", ""),
    ("password", ""),
    ("password", "password777"),
    ("username", "min")])
def test_auth_with_invalid_credentials_returns_401(field, value, credentials, client):
    bad_credentials = credentials | {field: value}
    response = client.auth(bad_credentials)

    assert response.status_code == 401, response.text


@pytest.mark.parametrize("field, value", [
    ("username", ""),
    ("password", ""),
    ("password", "password777"),
    ("username", "min")])
def test_auth_with_invalid_credentials_returns_error_without_token(field, value, credentials, client):
    bad_credentials = credentials | {field: value}
    response = client.auth(bad_credentials)

    data = response.json()
    assert "token" not in data, data
    assert data["reason"] == "Bad credentials", data


def test_put_with_token_updates_whole_booking(auth_token, created_booking, updated_body, client):
    booking_id = created_booking

    response = client.put_booking(booking_id, updated_body, token=auth_token)
    assert response.status_code == 200, response.text

    get_response = client.get_booking(booking_id)

    assert get_response.status_code == 200, get_response.text
    assert get_response.json() == updated_body


def test_patch_with_token_changes_only_one_field(created_booking, client, auth_token):
    booking_id = created_booking
    get_before = client.get_booking(booking_id)
    assert get_before.status_code == 200, get_before.text

    updated_firstname = {"firstname": fake.first_name() + "Updated"}
    response = client.patch_booking(booking_id, updated_firstname, token=auth_token)
    assert response.status_code == 200, response.text

    get_after = client.get_booking(booking_id)
    assert get_after.status_code == 200, get_after.text

    expected = get_before.json() | updated_firstname
    assert get_after.json() == expected


@pytest.mark.parametrize(
    "bad_token, expected_status",
    [
        pytest.param("werewr342gfd", 403, id="random"),
        pytest.param(
            None,
            401,
            id="none",
            marks=pytest.mark.xfail(
                reason="BUG-3: returns 403 instead of 401",
                strict=True,
                raises=AssertionError
            )
        ),
        pytest.param("", 403, id="empty"),
        pytest.param("null", 403, id="null")
    ]
)
def test_patch_with_bad_token_returns_expected_status(created_booking, client, bad_token, expected_status):
    booking_id = created_booking

    updated_firstname = {"firstname": fake.first_name() + "Updated"}
    patch_response = client.patch_booking(booking_id, updated_firstname, token=bad_token)
    assert patch_response.status_code == expected_status, patch_response.text


@pytest.mark.parametrize("bad_token", ["werewr342gfd", None, "", "null"],
                         ids=["random", "none", "empty", "null"])
def test_patch_with_bad_token_keeps_booking_unchanged(created_booking, client, booking_body, bad_token):
    booking_id = created_booking

    updated_firstname = {"firstname": fake.first_name() + "Updated"}
    patch_response = client.patch_booking(booking_id, updated_firstname, token=bad_token)
    assert 400 <= patch_response.status_code < 500, patch_response.text

    get_after = client.get_booking(booking_id)
    assert get_after.status_code == 200, get_after.text

    read_back = Booking.model_validate(get_after.json())
    assert read_back.model_dump() == booking_body


@pytest.mark.xfail(reason="BUG-4: returns 201 instead of 200",
                   strict=True,
                   raises=AssertionError)
def test_delete_with_token_returns_200(client, auth_token, created_booking):
    booking_id = created_booking

    delete_response = client.delete_booking(booking_id, token=auth_token)
    assert delete_response.status_code == 200, delete_response.text


def test_delete_with_token_removes_booking(client, auth_token, created_booking):
    booking_id = created_booking

    delete_response = client.delete_booking(booking_id, token=auth_token)
    assert 200 <= delete_response.status_code < 300, delete_response.text

    get_response = client.get_booking(booking_id)
    assert get_response.status_code == 404, get_response.text


@pytest.mark.parametrize(
    "bad_token, expected_status",
    [
        pytest.param("werewr342gfd", 403, id="random"),
        pytest.param(
            None,
            401,
            id="none",
            marks=pytest.mark.xfail(
                reason="BUG-3: returns 403 instead of 401",
                strict=True,
                raises=AssertionError
            )
        ),
        pytest.param("", 403, id="empty"),
        pytest.param("null", 403, id="null")
    ]
)
def test_delete_with_bad_token_returns_expected_status(created_booking, client, bad_token, expected_status):
    booking_id = created_booking

    delete_response = client.delete_booking(booking_id, token=bad_token)
    assert delete_response.status_code == expected_status, delete_response.text


@pytest.mark.parametrize("bad_token", ["werewr342gfd", None, "", "null"],
                         ids=["random", "none", "empty", "null"])
def test_delete_with_bad_token_keeps_booking(created_booking, client, booking_body, bad_token):
    booking_id = created_booking

    delete_response = client.delete_booking(booking_id, token=bad_token)
    assert 400 <= delete_response.status_code < 500, delete_response.text

    get_response = client.get_booking(booking_id)
    assert get_response.status_code == 200, get_response.text

    read_back = Booking.model_validate(get_response.json())
    assert read_back.model_dump() == booking_body


@pytest.mark.parametrize(
    "bad_token, expected_status",
    [
        pytest.param("sdfdfsdf123578sdffsd", 403, id="random"),
        pytest.param(
            None,
            401,
            id="none",
            marks=pytest.mark.xfail(
                reason="BUG-3: returns 403 instead of 401",
                strict=True,
                raises=AssertionError
            )
        ),
        pytest.param("", 403, id="empty"),
        pytest.param("null", 403, id="null")
    ]
)
def test_put_with_bad_token_returns_expected_status(
        created_booking, updated_body, client, bad_token, expected_status
):
    booking_id = created_booking

    put_response = client.put_booking(booking_id, updated_body, token=bad_token)
    assert put_response.status_code == expected_status, put_response.text


@pytest.mark.parametrize("bad_token", ["sdfdfsdf123578sdffsd", None, "", "null"],
                         ids=["random", "none", "empty", "null"])
def test_put_with_bad_token_keeps_booking_unchanged(created_booking, updated_body, client, booking_body, bad_token):
    booking_id = created_booking

    put_response = client.put_booking(booking_id, updated_body, token=bad_token)
    assert 400 <= put_response.status_code < 500, put_response.text

    get_response = client.get_booking(booking_id)
    assert get_response.status_code == 200, get_response.text

    read_back = Booking.model_validate(get_response.json())
    assert read_back.model_dump() == booking_body


def test_get_booking_with_unknown_id_returns_404(client):
    booking_id = 0
    response = client.get_booking(booking_id)

    assert response.status_code == 404, response.text


@pytest.mark.xfail(reason="BUG-6: returns 405 instead of 404",
                   strict=True,
                   raises=AssertionError)
def test_put_with_unknown_id_returns_404(client, auth_token, updated_body):
    booking_id = 0
    put_response = client.put_booking(booking_id, updated_body, token=auth_token)
    assert put_response.status_code == 404, put_response.text


@pytest.mark.xfail(reason="BUG-6: returns 405 instead of 404",
                   strict=True,
                   raises=AssertionError)
def test_patch_with_unknown_id_returns_404(client, auth_token):
    booking_id = 0
    updated_firstname = {"firstname": "Ghost"}
    patch_response = client.patch_booking(booking_id, updated_firstname, token=auth_token)
    assert patch_response.status_code == 404, patch_response.text


@pytest.mark.xfail(reason="BUG-6: returns 405 instead of 404",
                   strict=True,
                   raises=AssertionError)
def test_delete_with_unknown_id_returns_404(client, auth_token):
    booking_id = 0
    delete_response = client.delete_booking(booking_id, token=auth_token)
    assert delete_response.status_code == 404, delete_response.text


@pytest.mark.parametrize("missing_field", [
    "firstname",
    "lastname",
    "totalprice",
    "depositpaid",
    "bookingdates"])
@pytest.mark.xfail(reason="BUG-2: returns 500 instead of 400",
                   strict=True,
                   raises=AssertionError)
def test_post_booking_with_missing_field_is_rejected(booking_body, missing_field, client, auth_token):
    copy_booking_body = booking_body.copy()
    copy_booking_body.pop(missing_field)

    response = client.create_booking(copy_booking_body)

    if response.status_code == 200:
        booking_id = response.json()["bookingid"]
        delete_response = client.delete_booking(booking_id, token=auth_token)
        delete_response.raise_for_status()

    assert response.status_code == 400, response.text


@pytest.mark.xfail(reason="BUG-5: accepts text in totalprice, saves null",
                   strict=True,
                   raises=AssertionError)
def test_post_booking_with_string_totalprice_is_rejected(booking_body, client, auth_token):
    booking_body["totalprice"] = "test price"

    response = client.create_booking(booking_body)
    if response.status_code == 200:
        booking_id = response.json()["bookingid"]
        delete_response = client.delete_booking(booking_id, token=auth_token)
        delete_response.raise_for_status()

    assert response.status_code == 400, response.text


@pytest.mark.xfail(reason="BUG-7: accepts checkout before checkin, saves booking",
                   strict=True,
                   raises=AssertionError)
def test_post_booking_with_checkout_before_checkin_is_rejected(booking_body, client, auth_token):
    booking_body["bookingdates"]["checkin"] = "2026-03-05"
    booking_body["bookingdates"]["checkout"] = "2026-01-05"

    response = client.create_booking(booking_body)
    if response.status_code == 200:
        booking_id = response.json()["bookingid"]
        delete_response = client.delete_booking(booking_id, token=auth_token)
        delete_response.raise_for_status()

    assert response.status_code == 400, response.text
