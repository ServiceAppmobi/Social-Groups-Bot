"""Opt-in Dataverse lead sync. Never sends without explicit configuration."""
import json
import os
import time
from urllib.parse import urlparse
import urllib.parse
import urllib.request


def _request(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=25) as response:
        body = response.read().decode("utf-8")
        return json.loads(body) if body else {}


def _config():
    keys = ("DATAVERSE_URL", "DATAVERSE_TENANT_ID", "DATAVERSE_CLIENT_ID", "DATAVERSE_CLIENT_SECRET")
    values = {key: (os.getenv(key) or "").strip() for key in keys}
    return values if all(values.values()) else None


_VALIDATED_ORGS = set()


def _validate_lead_phone_fields(api, headers, org):
    if org in _VALIDATED_ORGS:
        return
    metadata = _request(
        api + "/EntityDefinitions(LogicalName='lead')/Attributes?$select=LogicalName&$filter=LogicalName eq 'telephone1' or LogicalName eq 'mobilephone'",
        headers=headers,
    )
    fields = {str(item.get("LogicalName", "")).lower() for item in metadata.get("value", [])}
    missing = {"telephone1", "mobilephone"} - fields
    if missing:
        raise RuntimeError("Dataverse lead metadata missing required phone fields: " + ", ".join(sorted(missing)))
    _VALIDATED_ORGS.add(org)


def sync_lead(lead):
    """Create one CRM lead idempotently by source URL; returns skipped/created."""
    cfg = _config()
    if not cfg or os.getenv("DATAVERSE_SYNC_ENABLED", "").lower() != "true":
        return "disabled"
    source = (lead.get("url") or "").strip()
    if not source.startswith(("https://", "http://")):
        return "skipped_no_source"
    org = cfg["DATAVERSE_URL"].rstrip("/")
    parsed_org = urlparse(org)
    if parsed_org.scheme != "https" or not parsed_org.netloc or parsed_org.path:
        raise RuntimeError("DATAVERSE_URL must be the HTTPS Dataverse organization root URL")
    token_url = "https://login.microsoftonline.com/{}/oauth2/v2.0/token".format(
        urllib.parse.quote(cfg["DATAVERSE_TENANT_ID"], safe="")
    )
    token_body = urllib.parse.urlencode({
        "client_id": cfg["DATAVERSE_CLIENT_ID"],
        "client_secret": cfg["DATAVERSE_CLIENT_SECRET"],
        "grant_type": "client_credentials",
        "scope": org + "/.default",
    }).encode()
    token = _request(token_url, token_body, {"Content-Type": "application/x-www-form-urlencoded"})["access_token"]
    api = org + "/api/data/v9.2"
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/json",
        "Content-Type": "application/json",
        "OData-Version": "4.0",
        "OData-MaxVersion": "4.0",
    }
    _validate_lead_phone_fields(api, headers, org)
    source_key = source[:200]
    escaped = source_key.replace("'", "''")
    query = urllib.parse.urlencode({
        "$select": "leadid",
        "$filter": "websiteurl eq '{}'".format(escaped),
        "$top": "1",
    })
    existing = _request(api + "/leads?" + query, headers=headers)
    if existing.get("value"):
        return "duplicate"
    phone = lead.get("phone")
    payload = {
        "subject": "ServiceApp social lead - {}".format(lead.get("country") or "unknown"),
        "companyname": (lead.get("author") or lead.get("title") or "Social media lead")[:100],
        "websiteurl": source_key,
        "description": (
            "Source: {}\nCountry: {}\nCity focus: {}\nPlatform: {}\n"
            "Lead type: {}\nTitle: {}\nContent: {}"
        ).format(source, lead.get("country") or "UNKNOWN", lead.get("city") or "",
                 lead.get("platform") or "", lead.get("lead_type") or "",
                 lead.get("title") or "", lead.get("content_snippet") or "")[:2000],
    }
    if phone:
        payload["telephone1"] = phone
        if lead.get("mobilephone"):
            payload["mobilephone"] = phone
    _request(api + "/leads", json.dumps(payload).encode(), headers, "POST")
    return "created"
