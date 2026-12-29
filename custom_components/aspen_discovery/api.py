from __future__ import annotations

import contextlib
import logging
from datetime import datetime
from html.parser import HTMLParser
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; HomeAssistant/AspenDiscovery)",
    "X-Requested-With": "XMLHttpRequest",
    "Accept": "application/json, text/javascript, */*; q=0.01",
}


class AspenDiscoveryAuthError(Exception):
    pass


class AspenDiscoveryConnectionError(Exception):
    pass


class AspenDiscoveryForbiddenError(AspenDiscoveryConnectionError):
    """The library refused the request."""


class AspenDiscoveryBlockedError(AspenDiscoveryConnectionError):
    """The library only allows web browsers, so no request can succeed."""


class _CheckoutsParser(HTMLParser):
    """Extract checkout records from the HTML fragment returned by getCheckouts AJAX.

    Each checkout block is a <div class="result row [bg-overdue]"> containing
    a result-title span/a and a "Due" label/value pair.
    """

    def __init__(self) -> None:
        super().__init__()
        self._results: list[dict] = []
        self._current: dict | None = None
        self._depth = 0
        self._record_depth: int | None = None
        self._in_title = False
        self._in_label = False
        self._after_due_label = False
        self._in_due_value = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        ad = dict(attrs)
        class_list = ad.get("class", "").split()

        if tag == "div":
            if "result" in class_list and "row" in class_list and self._current is None:
                self._record_depth = self._depth
                self._current = {
                    "title": "",
                    "dueDate": None,
                    "overdue": "bg-overdue" in class_list,
                }
            # Only track div depth — void elements (input, img) never call handle_endtag
            # so including them would permanently drift the counter.
            self._depth += 1

        if self._current is None:
            return

        if tag in ("a", "span") and "result-title" in class_list and "notranslate" in class_list:
            self._in_title = True

        if tag == "div" and "result-label" in class_list:
            self._in_label = True
            self._after_due_label = False

        if tag == "div" and "result-value" in class_list and self._after_due_label:
            self._in_due_value = True
            self._after_due_label = False

    def handle_endtag(self, tag: str) -> None:
        if tag in ("a", "span"):
            self._in_title = False

        if tag == "div":
            self._depth -= 1

            if self._in_label:
                self._in_label = False
            if self._in_due_value:
                self._in_due_value = False

            if (
                self._record_depth is not None
                and self._depth == self._record_depth
                and self._current is not None
            ):
                if self._current["title"] and self._current["dueDate"]:
                    self._results.append(self._current)
                self._current = None
                self._record_depth = None

    def handle_data(self, data: str) -> None:
        stripped = data.strip()
        if not stripped:
            return

        if self._in_title and self._current is not None and not self._current["title"]:
            self._current["title"] = stripped
            self._in_title = False

        if self._in_label:
            self._after_due_label = stripped.lower() == "due"

        if self._in_due_value and self._current is not None and not self._current["dueDate"]:
            # Smarty date_format default: '%b %e, %Y' → "May  4, 2026" (space-padded day)
            date_str = " ".join(stripped.split())
            with contextlib.suppress(ValueError):
                self._current["dueDate"] = datetime.strptime(date_str, "%b %d, %Y").date()

    @property
    def results(self) -> list[dict]:
        return self._results


class AspenDiscoveryClient:
    def __init__(self, base_url: str, username: str, password: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._username = username
        self._password = password
        self._session: aiohttp.ClientSession | None = None
        self.patron_name: str = ""

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                cookie_jar=aiohttp.CookieJar(),
                headers=_HEADERS,
            )
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def _request(
        self, method: str, path: str, params: dict[str, str], data: dict[str, str] | None = None
    ) -> dict[str, Any]:
        """Make a request and return its JSON, raising only this module's errors."""
        session = await self._get_session()
        try:
            async with session.request(
                method, f"{self._base_url}{path}", params=params, data=data
            ) as resp:
                if resp.headers.get("cf-mitigated") == "challenge":
                    raise AspenDiscoveryBlockedError("the site requires a browser check")
                if resp.status in (401, 403):
                    raise AspenDiscoveryForbiddenError(f"HTTP {resp.status}")
                resp.raise_for_status()
                result = await resp.json(content_type=None)
        except aiohttp.ClientResponseError as err:
            raise AspenDiscoveryConnectionError(f"HTTP {err.status}") from err
        except (aiohttp.ClientError, TimeoutError) as err:
            raise AspenDiscoveryConnectionError(type(err).__name__) from err
        except ValueError as err:
            raise AspenDiscoveryConnectionError("the response was not JSON") from err
        if not isinstance(result, dict):
            raise AspenDiscoveryConnectionError("unexpected response")
        return result

    async def login(self) -> str:
        """Login via AJAX and return the patron's display name."""
        data = await self._request(
            "POST",
            "/AJAX/JSON",
            {"method": "loginUser"},
            {"username": self._username, "password": self._password, "rememberMe": "false"},
        )
        result = data.get("result", {})
        if not result.get("success"):
            raise AspenDiscoveryAuthError("Invalid credentials")

        self.patron_name = result.get("name", "Library patron")
        return self.patron_name

    async def get_ils_summary(self) -> dict[str, Any]:
        """Fetch ILS account summary with checkout, hold and fine counts."""
        data = await self._request("GET", "/MyAccount/AJAX", {"method": "getMenuDataIls"})
        if not data.get("success"):
            raise AspenDiscoveryConnectionError("the library did not return an account summary")
        return data.get("summary", {})

    async def get_checkouts(self) -> list[dict[str, Any]] | None:
        """Fetch detailed checkout list with per-item due dates.

        Tries the JSON UserAPI first; falls back to parsing the session-based
        AJAX HTML response for libraries that block UserAPI by IP. Returns None
        if neither works, so that missing data is not mistaken for no checkouts.
        """
        for fetch in (self._get_checkouts_via_api, self._get_checkouts_via_ajax):
            try:
                result = await fetch()
            except AspenDiscoveryBlockedError:
                raise
            except AspenDiscoveryConnectionError as err:
                _LOGGER.debug("Checkout fetch failed: %s", err)
                continue
            if result is not None:
                return result
        return None

    async def _get_checkouts_via_api(self) -> list[dict[str, Any]] | None:
        """JSON UserAPI path."""
        data = await self._request(
            "POST",
            "/API/UserAPI",
            {"method": "getPatronCheckedOutItems"},
            {"username": self._username, "password": self._password, "source": "ils"},
        )
        result = data.get("result", data)
        if not result.get("success"):
            return None
        return result.get("checkedOutItems", [])

    async def _get_checkouts_via_ajax(self) -> list[dict[str, Any]] | None:
        """Session AJAX path — parses the HTML fragment returned by getCheckouts."""
        data = await self._request(
            "GET", "/MyAccount/AJAX", {"method": "getCheckouts", "source": "ils"}
        )
        if not data.get("success"):
            return None

        parser = _CheckoutsParser()
        parser.feed(data.get("checkouts", ""))
        _LOGGER.debug("Parsed %d checkouts from AJAX HTML", len(parser.results))
        return parser.results

    async def renew_all(self) -> dict[str, Any]:
        """Renew all eligible checkouts, returning whether any were and the library's messages."""
        data = await self._request(
            "POST",
            "/API/UserAPI",
            {"method": "renewAll"},
            {"username": self._username, "password": self._password},
        )
        result = data.get("result", data)
        if not isinstance(result, dict):
            raise AspenDiscoveryConnectionError("unexpected response")
        # Aspen uses "message" when a renewal fee needs confirming, or the login failed.
        messages = result.get("renewalMessage")
        if messages is None:
            if not result.get("confirmRenewalFee"):
                raise AspenDiscoveryConnectionError("the library rejected the request")
            messages = result.get("message", [])
        return {
            "success": bool(result.get("success")),
            "messages": messages if isinstance(messages, list) else [messages],
        }
