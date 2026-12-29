"""Unit tests for the API client, against a local web server."""

import asyncio

import pytest
from aiohttp import web

from custom_components.aspen_discovery.api import (
    AspenDiscoveryBlockedError,
    AspenDiscoveryClient,
    AspenDiscoveryConnectionError,
    AspenDiscoveryForbiddenError,
)


def _json(data):
    return lambda: web.json_response(data)


def _run(responses, call):
    """Serve a response per Aspen method, then call the client."""

    async def handler(request):
        return responses[request.query["method"]]()

    async def run():
        app = web.Application()
        app.router.add_route("*", "/{path:.*}", handler)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        client = AspenDiscoveryClient(f"http://127.0.0.1:{port}", "card", "SECRET-PIN")
        try:
            return await call(client)
        finally:
            await client.close()
            await runner.cleanup()

    return asyncio.run(run())


def _challenge():
    return web.Response(status=403, text="Just a moment...", headers={"cf-mitigated": "challenge"})


def _forbidden():
    return web.Response(status=403)


@pytest.mark.parametrize(
    ("response", "error"),
    [
        (_challenge, AspenDiscoveryBlockedError),
        (_forbidden, AspenDiscoveryForbiddenError),
        (lambda: web.Response(status=500), AspenDiscoveryConnectionError),
        (lambda: web.Response(text="<html>"), AspenDiscoveryConnectionError),
    ],
)
def test_login_failures(response, error):
    with pytest.raises(error) as raised:
        _run({"loginUser": response}, lambda client: client.login())

    assert type(raised.value) is error
    assert "SECRET-PIN" not in str(raised.value)


def test_summary_failure_is_not_an_empty_account():
    with pytest.raises(AspenDiscoveryConnectionError):
        _run({"getMenuDataIls": _json({"success": False})}, lambda client: client.get_ils_summary())


def test_checkouts_fall_back_to_the_web_page():
    responses = {
        "getPatronCheckedOutItems": _forbidden,
        "getCheckouts": _json({"success": True, "checkouts": "<div></div>"}),
    }

    assert _run(responses, lambda client: client.get_checkouts()) == []


def test_unavailable_checkouts_are_not_reported_as_none_borrowed():
    responses = {"getPatronCheckedOutItems": _forbidden, "getCheckouts": _forbidden}

    assert _run(responses, lambda client: client.get_checkouts()) is None


@pytest.mark.parametrize(
    ("result", "expected"),
    [
        (
            {"success": True, "title": "Renewed", "renewalMessage": ["1 of 2 titles were renewed"]},
            {"success": True, "messages": ["1 of 2 titles were renewed"]},
        ),
        (
            {"success": False, "confirmRenewalFee": True, "message": "There is a fee"},
            {"success": False, "messages": ["There is a fee"]},
        ),
    ],
)
def test_renew_all(result, expected):
    responses = {"renewAll": _json({"result": result})}

    assert _run(responses, lambda client: client.renew_all()) == expected


def test_renew_all_with_a_rejected_login():
    responses = {"renewAll": _json({"result": {"success": False, "message": "Login unsuccessful"}})}

    with pytest.raises(AspenDiscoveryConnectionError):
        _run(responses, lambda client: client.renew_all())
