"""Explicitly allowlisted, on-demand wireless hdc connection management."""

from __future__ import annotations

import ipaddress
import math
import re
import time
from collections.abc import Collection
from dataclasses import dataclass

from moyu_harmony_pilot.hdc.client import HdcClient, _effective_result, _raise_for_result
from moyu_harmony_pilot.hdc.errors import (
    DeviceOfflineError,
    DeviceUnauthorizedError,
    HdcCommandError,
    HdcInvalidArgumentError,
    HdcTimeoutError,
)
from moyu_harmony_pilot.hdc.models import ConnectionState


def _endpoint(value: str) -> str:
    """Accept only a literal IPv4 address and an explicitly specified TCP port."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9.]+:[0-9]{1,5}", value):
        raise HdcInvalidArgumentError("Wireless endpoint must be an IPv4 literal and port.")
    host, port_text = value.split(":")
    try:
        address = ipaddress.IPv4Address(host)
    except ipaddress.AddressValueError as exc:
        raise HdcInvalidArgumentError("Invalid wireless IPv4 address.") from exc
    port = int(port_text)
    if (
        address.is_unspecified
        or address.is_multicast
        or int(address) == 0xFFFFFFFF
        or not 1 <= port <= 65535
        or str(port) != port_text
    ):
        raise HdcInvalidArgumentError("Invalid wireless IPv4 address or TCP port.")
    return f"{address}:{port}"


def _deadline(timeout: float) -> float:
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise HdcInvalidArgumentError("Wireless timeout must be a positive finite number.")
    if not math.isfinite(timeout) or timeout <= 0:
        raise HdcInvalidArgumentError("Wireless timeout must be a positive finite number.")
    return time.monotonic() + timeout


def _remaining(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise HdcTimeoutError("Wireless connection operation exceeded its timeout.")
    return remaining


@dataclass(frozen=True, slots=True)
class WirelessStatus:
    """Target-list state and, when responsive, its read-only API version."""

    state: ConnectionState
    present: bool
    api_version: int | None = None

    @property
    def responsive(self) -> bool:
        """Whether the target also answered the read-only device probe."""
        return self.state == ConnectionState.ONLINE and self.api_version is not None


class WirelessHdcManager:
    """Manage only explicitly allowlisted IPv4:port targets; never retry device commands."""

    def __init__(self, client: HdcClient, *, allowed_endpoints: Collection[str]) -> None:
        if isinstance(allowed_endpoints, (str, bytes)) or not allowed_endpoints:
            raise HdcInvalidArgumentError("Provide a non-empty collection of allowed endpoints.")
        self._client = client
        self._allowed = frozenset(_endpoint(value) for value in allowed_endpoints)

    def _allowed_endpoint(self, endpoint: str) -> str:
        valid = _endpoint(endpoint)
        if valid not in self._allowed:
            raise HdcInvalidArgumentError("Wireless endpoint is not explicitly allowlisted.")
        return valid

    def status(self, endpoint: str, *, timeout: float = 15.0) -> WirelessStatus:
        """Read the target list and probe an online device without changing its state."""
        valid = self._allowed_endpoint(endpoint)
        return self._status(valid, _deadline(timeout))

    def _status(self, endpoint: str, deadline: float) -> WirelessStatus:
        targets = [
            target
            for target in self._client.list_targets(timeout=_remaining(deadline), strict=True)
            if target.serial == endpoint
        ]
        if not targets:
            return WirelessStatus(ConnectionState.OFFLINE, present=False)
        if len(targets) != 1 or targets[0].transport.upper() != "TCP":
            raise HdcCommandError("Wireless target list entry is ambiguous or not TCP.")
        state = targets[0].connection_state
        if state != ConnectionState.ONLINE:
            return WirelessStatus(state, present=True)
        try:
            api_version = self._client.get_param(
                endpoint, "const.ohos.apiversion", timeout=_remaining(deadline)
            )
        except DeviceOfflineError:
            return WirelessStatus(ConnectionState.OFFLINE, present=True)
        except DeviceUnauthorizedError:
            return WirelessStatus(ConnectionState.UNAUTHORIZED, present=True)
        if not re.fullmatch(r"[0-9]{1,4}", api_version) or int(api_version) == 0:
            raise HdcCommandError("Wireless target did not return a valid API version.")
        return WirelessStatus(ConnectionState.ONLINE, present=True, api_version=int(api_version))

    def connect(self, endpoint: str, *, timeout: float = 30.0) -> WirelessStatus:
        """Attempt one explicit connection, then verify it using a read-only probe."""
        valid = self._allowed_endpoint(endpoint)
        return self._connect(valid, _deadline(timeout))

    def _connect(self, endpoint: str, deadline: float) -> WirelessStatus:
        try:
            result = _effective_result(
                self._client.transport.execute(
                    ["tconn", endpoint], target=None, timeout=_remaining(deadline)
                )
            )
            _raise_for_result(result, context="hdc tconn")
            status = self._status(endpoint, deadline)
        except HdcTimeoutError as exc:
            raise HdcTimeoutError(
                "Wireless connection outcome is uncertain; check status before trying again.",
                retryable=False,
                hint="Call status(endpoint) to check the connection before any further attempt.",
                result=exc.result,
            ) from exc
        if status.state == ConnectionState.UNAUTHORIZED:
            raise DeviceUnauthorizedError(
                "Wireless target requires device-side debugging authorization."
            )
        if status.state == ConnectionState.OFFLINE:
            raise DeviceOfflineError("Wireless target is not connected after hdc tconn.")
        if not status.responsive:
            raise HdcCommandError("Wireless target connection state is unknown.")
        return status

    def ensure_connected(self, endpoint: str, *, timeout: float = 30.0) -> WirelessStatus:
        """Check health and make at most one connection attempt when absent or offline."""
        valid = self._allowed_endpoint(endpoint)
        deadline = _deadline(timeout)
        status = self._status(valid, deadline)
        if status.responsive:
            return status
        if status.state == ConnectionState.UNAUTHORIZED:
            raise DeviceUnauthorizedError(
                "Wireless target requires device-side debugging authorization."
            )
        if status.state != ConnectionState.OFFLINE:
            raise HdcCommandError("Wireless target connection state is unknown.")
        return self._connect(valid, deadline)
