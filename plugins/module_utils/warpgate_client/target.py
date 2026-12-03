"""
Target management for the Warpgate API

This module provides functions to manage Warpgate targets (SSH, HTTP, MySQL, PostgreSQL).
"""

from __future__ import annotations

import urllib.parse
from typing import Any

from .client import WarpgateAPIError, path_segment, provider_label

# TLS mode constants
TLS_MODE_DISABLED = "Disabled"
TLS_MODE_PREFERRED = "Preferred"
TLS_MODE_REQUIRED = "Required"

REDACTED = "********"
_SECRET_KEYS = frozenset({"password", "token", "private_key"})


def _redact_url_userinfo(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    if "@" not in parts.netloc:
        return url
    host = parts.netloc.rsplit("@", 1)[1]
    return urllib.parse.urlunsplit(parts._replace(netloc=f"{REDACTED}@{host}"))


def redact_options(value: Any) -> Any:
    """Return a copy of target options with credentials and header values masked"""
    if isinstance(value, dict):
        redacted = {}
        for key, item in value.items():
            if key in _SECRET_KEYS and item and not str(item).startswith("secret://"):
                redacted[key] = REDACTED
            elif key == "headers" and isinstance(item, dict):
                redacted[key] = {name: REDACTED for name in item}
            elif key == "url" and isinstance(item, str):
                redacted[key] = _redact_url_userinfo(item)
            else:
                redacted[key] = redact_options(item)
        return redacted
    if isinstance(value, list):
        return [redact_options(item) for item in value]
    return value


class TLS:
    """Represents TLS configuration for a target"""

    def __init__(self, mode: str, verify: bool):
        self.mode = mode
        self.verify = verify

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {"mode": self.mode, "verify": self.verify}


class Target:
    """Represents a Warpgate target"""

    def __init__(
        self,
        id: str,
        name: str,
        description: str = "",
        group_id: str = "",
        allow_roles: list[str] | None = None,
        options: dict[str, Any] | None = None,
        rate_limit_bytes_per_second: int | None = None,
        provider: str | None = None,
    ):
        self.id = id
        self.name = name
        self.description = description
        self.group_id = group_id
        self.allow_roles = allow_roles or []
        self.options = options or {}
        self.rate_limit_bytes_per_second = rate_limit_bytes_per_second
        self.provider = provider

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Target":
        """Create a Target from a dictionary"""
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            group_id=data.get("group_id", ""),
            allow_roles=data.get("allow_roles", []),
            options=data.get("options", {}),
            rate_limit_bytes_per_second=data.get("rate_limit_bytes_per_second"),
            provider=provider_label(data),
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the target for module output"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "group_id": self.group_id,
            "allow_roles": list(self.allow_roles),
            "options": redact_options(self.options),
            "rate_limit_bytes_per_second": self.rate_limit_bytes_per_second,
            "provider": self.provider,
        }


def get_targets(client, search: str = "") -> list[Target]:
    """
    Retrieves all targets from the Warpgate API, optionally filtered by search term.

    Args:
        client: WarpgateClient instance
        search: Optional search term to filter targets

    Returns:
        List of Target objects
    """
    path = "/targets"
    if search:
        path += f"?search={urllib.parse.quote(search)}"

    response = client._request("GET", path)
    return [Target.from_dict(target) for target in response]


def get_target(client, target_id: str) -> Target | None:
    """
    Retrieves a specific target by ID from the Warpgate API.

    Args:
        client: WarpgateClient instance
        target_id: Target ID

    Returns:
        Target object if found, None otherwise
    """
    try:
        response = client._request("GET", f"/targets/{path_segment(target_id)}")
        return Target.from_dict(response)
    except WarpgateAPIError as e:
        if e.status_code == 404:
            return None
        raise


def create_target(
    client,
    name: str,
    description: str = "",
    group_id: str = "",
    options: dict[str, Any] | None = None,
    rate_limit_bytes_per_second: int | None = None,
    require_approval: bool = False,
    ticket_requests_disabled: bool = False,
    ticket_require_approval: bool = False,
) -> Target:
    """
    Creates a new target in Warpgate with the provided name, description, and configuration options.

    Args:
        client: WarpgateClient instance
        name: Target name
        description: Optional description
        group_id: Optional target group ID
        options: Target options (SSH, HTTP, MySQL, or PostgreSQL configuration)
        rate_limit_bytes_per_second: Optional upstream bandwidth limit
        require_approval: Require admin approval before a session connects
            (Warpgate >= 0.29, required by the API).
        ticket_requests_disabled: Disable ticket self-service requests for this
            target (Warpgate >= 0.29, required by the API).
        ticket_require_approval: Require admin approval for ticket requests to
            this target (Warpgate >= 0.29, required by the API).

    Returns:
        Created Target object
    """
    body: dict[str, Any] = {
        "name": name,
        "description": description,
        "options": options or {},
        "require_approval": require_approval,
        "ticket_requests_disabled": ticket_requests_disabled,
        "ticket_require_approval": ticket_require_approval,
    }
    if group_id and group_id.strip():
        body["group_id"] = group_id
    if rate_limit_bytes_per_second is not None:
        body["rate_limit_bytes_per_second"] = rate_limit_bytes_per_second
    response = client._request("POST", "/targets", body)
    return Target.from_dict(response)


def update_target(
    client,
    target_id: str,
    name: str,
    description: str = "",
    group_id: str = "",
    options: dict[str, Any] | None = None,
    rate_limit_bytes_per_second: int | None = None,
    require_approval: bool = False,
    ticket_requests_disabled: bool = False,
    ticket_require_approval: bool = False,
) -> Target:
    """
    Updates an existing target's information including name, description, and configuration options.

    Args:
        client: WarpgateClient instance
        target_id: Target ID
        name: Updated target name
        description: Updated description
        group_id: Updated target group ID
        options: Updated target options
        rate_limit_bytes_per_second: Optional upstream bandwidth limit
        require_approval: Require admin approval before a session connects
            (Warpgate >= 0.29, required by the API).
        ticket_requests_disabled: Disable ticket self-service requests for this
            target (Warpgate >= 0.29, required by the API).
        ticket_require_approval: Require admin approval for ticket requests to
            this target (Warpgate >= 0.29, required by the API).

    Returns:
        Updated Target object
    """
    body: dict[str, Any] = {
        "name": name,
        "description": description,
        "options": options or {},
        "require_approval": require_approval,
        "ticket_requests_disabled": ticket_requests_disabled,
        "ticket_require_approval": ticket_require_approval,
    }
    if group_id and group_id.strip():
        body["group_id"] = group_id
    if rate_limit_bytes_per_second is not None:
        body["rate_limit_bytes_per_second"] = rate_limit_bytes_per_second
    response = client._request("PUT", f"/targets/{path_segment(target_id)}", body)
    return Target.from_dict(response)


def delete_target(client, target_id: str) -> None:
    """
    Removes a target from Warpgate by its ID.

    Args:
        client: WarpgateClient instance
        target_id: Target ID to delete
    """
    client._request("DELETE", f"/targets/{path_segment(target_id)}")
