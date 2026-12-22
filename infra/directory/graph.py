"""Delegated Microsoft Graph access for the provisioning operator only."""

import time

import requests
from azure.core.exceptions import ClientAuthenticationError
from azure.identity import DefaultAzureCredential

GRAPH = "https://graph.microsoft.com/v1.0/"


class ProvisionError(RuntimeError):
    """A message safe to display without directory or account identifiers."""


class Graph:
    def __init__(self, credential: DefaultAzureCredential, *, read_only=False):
        self.credential = credential
        self.writes = 0
        self.read_only = read_only

    def request(self, operation, path, method="GET", body=None):
        if self.read_only and method != "GET":
            raise ProvisionError(
                "Directory drift detected. Reconcile presenters before deploying."
            )
        url = GRAPH + path
        try:
            token = self.credential.get_token("https://graph.microsoft.com/.default")
        except ClientAuthenticationError:
            raise ProvisionError(
                "Graph sign-in failed. Check the Azure CLI account."
            ) from None

        headers = {"Authorization": f"Bearer {token.token}"}
        if "%24count=true" in path:
            headers["ConsistencyLevel"] = "eventual"
        for attempt in range(4):
            try:
                response = requests.request(
                    method,
                    url,
                    json=body,
                    timeout=30,
                    allow_redirects=False,
                    headers=headers,
                )
            except requests.RequestException:
                raise ProvisionError(
                    f"{operation}: Graph connection failed. Verify before retrying."
                ) from None

            if response.status_code in (401, 403):
                raise ProvisionError(
                    f"{operation}: access denied. Check delegated permissions and "
                    "the directory role; an authorised operator can run the directory step separately."
                )
            if 200 <= response.status_code < 300:
                if method != "GET":
                    self.writes += 1
                if response.status_code == 204:
                    return {}
                try:
                    data = response.json()
                except ValueError:
                    raise ProvisionError(
                        f"{operation}: invalid Graph response."
                    ) from None
                if not isinstance(data, dict):
                    raise ProvisionError(f"{operation}: expected a Graph object.")
                return data

            # Do not replay a create after an ambiguous server failure.
            retryable = (
                response.status_code == 429
                or (method == "GET" and response.status_code in (502, 503, 504))
                or (
                    response.status_code == 404
                    and path.startswith("applications(appId=")
                )
            )
            delay = response.headers.get("Retry-After", str(2**attempt))
            if (
                not retryable
                or attempt == 3
                or not delay.isdecimal()
                or int(delay) > 15
            ):
                raise ProvisionError(
                    f"{operation}: Graph returned HTTP {response.status_code}."
                )
            time.sleep(int(delay))

    def list(self, operation, path):
        items = []
        seen = set()
        while path:
            if path in seen or len(seen) == 100:
                raise ProvisionError(f"{operation}: incomplete Graph pagination.")
            seen.add(path)
            page = self.request(operation, path)
            if not isinstance(page.get("value"), list):
                raise ProvisionError(f"{operation}: missing Graph collection.")
            items.extend(page["value"])
            link = page.get("@odata.nextLink")
            if link is None:
                return items
            if not isinstance(link, str) or not link.startswith(GRAPH) or link == GRAPH:
                raise ProvisionError(f"{operation}: unexpected pagination target.")
            path = link.removeprefix(GRAPH)
