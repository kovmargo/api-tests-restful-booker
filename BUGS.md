# Bugs found in Restful-Booker

## BUG-1: POST /auth with invalid credentials returns 200

Steps: POST /auth with invalid credentials (tried: empty username, empty password, wrong password, wrong username)
Expected: 401 Unauthorized
Actual: 200 OK, body {"reason": "Bad credentials"}, no token
Note: HTTP 401 is a proposed API design improvement, not an explicitly documented requirement.
Test: test_auth_with_invalid_credentials_returns_401

## BUG-2: POST /booking without one required field returns 500

Steps: POST /booking with a valid body, but remove ONE required field (tried each: firstname, lastname, totalprice,
depositpaid, bookingdates)
Expected: 400 Bad Request with a message about the missing field
Actual: 500, body "Internal Server Error" (same for all 5 fields)
Test: test_post_booking_with_missing_field_is_rejected

## BUG-3: PUT, PATCH, DELETE /booking/{id} without token return 403

Steps: PUT, PATCH or DELETE /booking/{id} with no Cookie / Authorization header
Expected: 401 Unauthorized (client is not authenticated)
Actual: 403 Forbidden (data is not changed, which is correct)
Note: HTTP 401 is a proposed API design improvement, not an explicitly documented requirement.
Test: test_put_with_bad_token_returns_expected_status[none], test_patch_with_bad_token_returns_expected_status[none],
test_delete_with_bad_token_returns_expected_status[none]

## BUG-4: DELETE /booking/{id} returns 201

Steps: DELETE /booking/{id} with a valid token
Expected: 200 OK
Actual: 201 Created (booking is really deleted, GET returns 404)
Note: HTTP 200 is a proposed API design improvement, not an explicitly documented requirement.
Test: test_delete_with_token_returns_200

## BUG-5: POST /booking with text in totalprice returns 200 and saves null

Steps: POST /booking with a valid body, but "totalprice": "test price"
Expected: 400 Bad Request (totalprice must be a number)
Actual: 200 OK, booking is created with "totalprice": null (the price is silently lost)
Test: test_post_booking_with_string_totalprice_is_rejected

## BUG-6: PUT/PATCH/DELETE /booking/{id} with unknown id returns 405

Steps: PUT/PATCH/DELETE /booking/0 with a valid token (and a valid body for PUT/PATCH)
Expected: 404 Not Found (booking does not exist)
Actual: 405 Method Not Allowed (but PUT/PATCH/DELETE work for existing ids, so the method IS allowed)
Test: test_put_with_unknown_id_returns_404, test_patch_with_unknown_id_returns_404,
test_delete_with_unknown_id_returns_404

## BUG-7: POST /booking with checkout before checkin returns 200 and saves the booking

Steps: POST /booking with a valid body, but "checkin": "2026-03-05" and "checkout": "2026-01-05"
Expected: 400 Bad Request (checkout must be after checkin)
Actual: 200 OK, booking is created with the impossible dates (negative length of stay)
Test: 	test_post_booking_with_checkout_before_checkin_is_rejected
