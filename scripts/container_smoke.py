"""Check the real Compose stack, checkout and persistence using only stdlib.

Requires a running stack on WEB_PORT. Recreates both containers, preserving volumes.
Run against a disposable exercise stack, never against an existing customer database.
"""
import http.cookiejar
import json
import os
import subprocess
import urllib.parse
import urllib.request
import uuid


def main():
    base = f"http://127.0.0.1:{os.environ.get('WEB_PORT', '5001')}"
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
    )

    def request(path, data=None):
        body = None if data is None else urllib.parse.urlencode(data).encode()
        with opener.open(base + path, data=body, timeout=10) as response:
            return response.read()

    assert json.loads(request("/healthz"))["status"] == "ok"
    products = json.loads(request("/api/products"))
    assert len(products) >= 20
    request(f"/cart/add/{products[0]['id']}", {"quantity": "2"})
    assert json.loads(request("/api/cart/count"))["count"] == 2
    email = f"shop-{uuid.uuid4().hex}@example.test"
    checkout = urllib.parse.urlencode({
        "name": "Sam O'Connor", "email": email, "address": "Testweg 1",
    }).encode()
    with opener.open(base + "/checkout", data=checkout, timeout=10) as response:
        order_path = urllib.parse.urlsplit(response.geturl()).path
        assert b"Order Confirmed" in response.read()

    # The order must still exist after replacing both the web and database containers.
    command = ["docker", "compose", "--env-file", os.environ.get("COMPOSE_ENV_FILE", ".env.container")]
    subprocess.run(command + ["down"], check=True)
    subprocess.run(command + ["up", "-d", "--wait", "--wait-timeout", "120"], check=True)
    assert email.encode() in request(order_path)
    print("PASS: health, catalogue, cart, checkout, DB writes, persistence after recreation")


if __name__ == "__main__":
    main()
