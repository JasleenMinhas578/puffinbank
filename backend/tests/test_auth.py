import pytest
"""Login and permissions, through the HTTP API."""
from tests.conftest import PASSWORD


def test_login_returns_a_token_that_works(client, bank):
    bank.user()
    response = client.post("/auth/login", json={"email": "user1@test.example", "password": PASSWORD})
    assert response.status_code == 200
    token = response.json()["access_token"]

    me = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "user1@test.example"
    assert "password_hash" not in me.json()


def test_wrong_password_and_unknown_email_look_the_same(client, bank):
    bank.user()
    wrong = client.post("/auth/login", json={"email": "user1@test.example", "password": "nope"})
    unknown = client.post("/auth/login", json={"email": "nobody@test.example", "password": "nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_requests_without_a_valid_token_are_refused(client, conn):
    assert client.get("/accounts").status_code == 401
    assert client.get("/accounts", headers={"Authorization": "Bearer not-a-token"}).status_code == 401


def test_customer_sees_only_their_own_accounts(client, bank):
    alice, bob = bank.user(), bank.user()
    a = bank.account(alice, 10_000)
    bank.account(bob, 2_000)

    accounts = client.get("/accounts", headers=bank.headers(alice)).json()
    assert [row["id"] for row in accounts] == [str(a["id"])]


def test_guessing_another_customers_account_id_gives_not_found(client, bank):
    alice, bob = bank.user(), bank.user()
    a = bank.account(alice, 10_000)

    response = client.get(f"/accounts/{a['id']}/transactions", headers=bank.headers(bob))
    assert response.status_code == 404


def test_employee_can_read_history_but_has_no_accounts(client, bank):
    alice, employee = bank.user(), bank.user("employee")
    a = bank.account(alice, 10_000)

    assert client.get(f"/accounts/{a['id']}/transactions", headers=bank.headers(employee)).status_code == 200
    assert client.get("/accounts", headers=bank.headers(employee)).status_code == 403


def test_admin_cannot_read_account_history(client, bank):
    alice, admin = bank.user(), bank.user("admin")
    a = bank.account(alice, 10_000)
    assert client.get(f"/accounts/{a['id']}/transactions", headers=bank.headers(admin)).status_code == 403


def test_transfer_through_the_api(client, bank):
    alice, bob = bank.user(), bank.user()
    a, b = bank.account(alice, 10_000), bank.account(bob, 0)
    body = {
        "from_account_id": str(a["id"]),
        "to_account_number": b["account_number"],
        "amount_cents": 5_000,
        "idempotency_key": "api-key-0001",
    }
    first = client.post("/transfers", json=body, headers=bank.headers(alice))
    again = client.post("/transfers", json=body, headers=bank.headers(alice))

    assert first.status_code == 200 and first.json()["status"] == "completed"
    assert again.json()["id"] == first.json()["id"]
    assert bank.balance(a) == 5_000

    history = client.get(f"/accounts/{a['id']}/transactions", headers=bank.headers(alice)).json()
    assert [(t["direction"], t["amount_cents"]) for t in history["transactions"]] == [("out", 5_000)]


def test_five_wrong_passwords_lock_the_login(conn, bank):
    from app.errors import NotAuthenticated
    from app.services import auth
    user = bank.user()
    email = conn.execute("SELECT email FROM users WHERE id = %s", (user.id,)).fetchone()["email"]
    for _ in range(5):
        with pytest.raises(NotAuthenticated, match="do not match"):
            auth.login(conn, email, "wrong-password")
    with pytest.raises(NotAuthenticated, match="locked for 15 minutes"):
        auth.login(conn, email, "wrong-password")
    assert conn.execute("SELECT count(*) AS n FROM audit_log WHERE action = 'login.failed'").fetchone()["n"] == 5
