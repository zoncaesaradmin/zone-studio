#!/usr/bin/env python3
"""Profile and package-component contract for geo-zone."""
import json
from functools import lru_cache
from pathlib import Path

from config_query import load


SCHEMA = "package/v1"
SERVICE_ID = "geo-zone"
INSTALL_DIR = "~/.geo-zone"
PACKAGE_ROOT = SERVICE_ID

CATALOG_FILE = Path(__file__).resolve().parent.parent / "config" / "catalog.ml"


@lru_cache(maxsize=1)
def catalog():
    try:
        value = load(CATALOG_FILE)
    except (OSError, ValueError) as error:
        raise ValueError(f"cannot load package catalog {CATALOG_FILE}: {error}") from error
    if not isinstance(value, dict) or value.get("schema") != "catalog/v1":
        raise ValueError("unsupported package catalog schema")
    components = value.get("components")
    profiles = value.get("profiles")
    if value.get("service_id") != SERVICE_ID:
        raise ValueError(f"package catalog must define service_id {SERVICE_ID!r}")
    if not isinstance(components, dict) or not isinstance(profiles, dict):
        raise ValueError("package catalog must define components and profiles maps")
    for profile_name, definition in profiles.items():
        if not isinstance(definition, dict) or not isinstance(definition.get("components"), list):
            raise ValueError(f"profile {profile_name!r} must define a components list")
        names = definition["components"]
        if not names or len(names) != len(set(names)):
            raise ValueError(f"profile {profile_name!r} has an invalid components list")
        missing = [name for name in names if name not in components]
        if missing:
            raise ValueError(f"profile {profile_name!r} references unknown components: {missing}")
    return value


def components_for(profile):
    profiles = catalog()["profiles"]
    try:
        values = profiles[profile]["components"]
    except KeyError as error:
        supported = ", ".join(sorted(profiles))
        raise ValueError(f"unsupported profile {profile!r}; supported profiles: {supported}") from error
    if not isinstance(values, list) or not values:
        raise ValueError(f"profile {profile!r} must define a non-empty components list")
    return list(values)


def validate(profile, components):
    expected = components_for(profile)
    if not isinstance(components, (list, tuple)) or not components:
        raise ValueError("package.components must be a non-empty list")
    actual = [str(component) for component in components]
    if len(actual) != len(set(actual)):
        raise ValueError("package.components must not contain duplicates")
    if actual != expected:
        raise ValueError(
            f"profile {profile!r} requires package.components={expected!r}; got {actual!r}"
        )
    return actual


def manifest(profile, components):
    catalog_data = catalog()
    return {
        "schema": SCHEMA,
        "profile": profile,
        "components": validate(profile, components),
        "install_dir": catalog_data.get("install_dir", INSTALL_DIR),
        "service_id": catalog_data.get("service_id", SERVICE_ID),
    }


def manifest_json(profile, components):
    return (json.dumps(manifest(profile, components), indent=2, sort_keys=True) + "\n").encode()
