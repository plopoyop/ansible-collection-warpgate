"""
Target group management for the Warpgate API

This module provides functions to manage Warpgate target groups.
"""

from __future__ import annotations

import urllib.parse
from typing import Any

from .client import WarpgateAPIError, path_segment, provider_label


class TargetGroup:
    """Represents a Warpgate target group"""

    def __init__(
        self,
        id: str,
        name: str,
        description: str = "",
        color: str = "",
        provider: str | None = None,
    ):
        self.id = id
        self.name = name
        self.description = description
        self.color = color
        self.provider = provider

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TargetGroup":
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", "") or "",
            color=data.get("color", "") or "",
            provider=provider_label(data),
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the target group for module output"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "color": self.color,
            "provider": self.provider,
        }


def get_target_groups(client, search: str = "") -> list[TargetGroup]:
    """
    Retrieves all target groups from the Warpgate API, optionally filtered by search term.

    Note: This relies on the `/target-groups` listing endpoint.
    """
    path = "/target-groups"
    if search:
        path += f"?search={urllib.parse.quote(search)}"

    response = client._request("GET", path)
    return [TargetGroup.from_dict(item) for item in response]


def get_target_group(client, group_id: str) -> TargetGroup | None:
    """Retrieves a specific target group by ID. Returns None if not found."""
    try:
        response = client._request("GET", f"/target-groups/{path_segment(group_id)}")
        return TargetGroup.from_dict(response)
    except WarpgateAPIError as e:
        if e.status_code == 404:
            return None
        raise


def create_target_group(
    client, name: str, description: str = "", color: str = ""
) -> TargetGroup:
    """Creates a new target group."""
    body: dict[str, Any] = {
        "name": name,
        "description": description,
    }
    if color:
        body["color"] = color

    response = client._request("POST", "/target-groups", body)
    return TargetGroup.from_dict(response)


def update_target_group(
    client, group_id: str, name: str, description: str = "", color: str = ""
) -> TargetGroup:
    """Updates an existing target group."""
    body: dict[str, Any] = {
        "name": name,
        "description": description,
    }
    if color:
        body["color"] = color

    response = client._request("PUT", f"/target-groups/{path_segment(group_id)}", body)
    return TargetGroup.from_dict(response)


def delete_target_group(client, group_id: str) -> None:
    """Deletes a target group by ID."""
    client._request("DELETE", f"/target-groups/{path_segment(group_id)}")
