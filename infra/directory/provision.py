"""Provision the hub's Entra application, enterprise application and presenters."""

import json
import logging
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from urllib.parse import quote, urlencode
from uuid import NAMESPACE_URL, UUID, uuid5

from azure.identity import DefaultAzureCredential

from .graph import GRAPH, Graph, ProvisionError


def require(condition, message):
    if not condition:
        raise ProvisionError(message)


def identifier(value):
    try:
        parsed = UUID(str(value))
    except ValueError:
        raise ProvisionError("Missing or invalid directory identifier.") from None
    require(parsed.int != 0, "Empty directory identifier.")
    return str(parsed)


@dataclass(frozen=True, repr=False)
class Config:
    environment: str
    name: str
    domain: str
    tenant: str
    owner: str
    presenters: frozenset[str]
    app_id: str | None

    @classmethod
    def from_env(cls, env):
        def required(key):
            value = env.get(key, "").strip()
            require(value, f"Set {key} in the private azd environment.")
            return value

        name = required("HUB_CONTAINER_APP_NAME")
        domain = required("HUB_ENVIRONMENT_DOMAIN")
        location = required("AZURE_LOCATION")
        require(
            re.fullmatch(r"ca-hub-[a-z0-9]{13}", name)
            and re.fullmatch(r"[a-z0-9-]+\.[a-z0-9]+\.azurecontainerapps\.io", domain)
            and domain.endswith(f".{location}.azurecontainerapps.io"),
            "Unexpected Container Apps environment binding.",
        )
        owner = identifier(required("HUB_OWNER_ID"))
        users = [
            identifier(v.strip()) for v in required("HUB_PRESENTER_IDS").split(",")
        ]
        require(len(users) == len(set(users)), "Duplicate presenter in configuration.")
        require(owner in users, "The hub owner must remain a presenter.")
        return cls(
            required("AZURE_ENV_NAME"),
            name,
            domain,
            identifier(required("HUB_TENANT_ID")),
            owner,
            frozenset(users),
            identifier(required("HUB_ENTRA_APP_ID"))
            if "HUB_ENTRA_APP_ID" in env
            else None,
        )

    @property
    def callback(self):
        return f"https://{self.name}.{self.domain}/.auth/login/aad/callback"

    @property
    def tag(self):
        return f"hub:{self.name}"

    @property
    def role_id(self):
        return str(uuid5(NAMESPACE_URL, self.callback + "#Presenter"))

    def registration(self):
        return {
            "displayName": self.name,
            "tags": [self.tag],
            "signInAudience": "AzureADMyOrg",
            "web": {
                "redirectUris": [self.callback],
                "implicitGrantSettings": {
                    "enableIdTokenIssuance": True,
                    "enableAccessTokenIssuance": False,
                },
            },
            "appRoles": [
                {
                    "id": self.role_id,
                    "value": "Presenter",
                    "displayName": "Presenter",
                    "description": "Open and present published hub demos.",
                    "allowedMemberTypes": ["User"],
                    "isEnabled": True,
                }
            ],
        }


def wait_for(read, message):
    for delay in (0, 1, 2, 4, 8, 12):
        if delay:
            time.sleep(delay)
        result = read()
        if result:
            return result
    raise ProvisionError(message)


def validate_role(obj, config):
    roles = obj["appRoles"]
    require(len(roles) == 1, "Unexpected role definitions.")
    role = roles[0]
    require(
        role["id"] == config.role_id
        and role["value"] == "Presenter"
        and role["allowedMemberTypes"] == ["User"]
        and role["isEnabled"] is True,
        "Presenter role does not match this environment.",
    )


def application(graph, config, save):
    query = urlencode(
        {
            "$filter": f"tags/any(t:t eq '{config.tag}')",
            "$count": "true",
            "$select": "appId",
        }
    )
    matches = graph.list("Find hub registration", f"applications?{query}")
    app_id = config.app_id
    if app_id is None:
        require(
            not matches,
            "An existing hub registration needs its verified HUB_ENTRA_APP_ID.",
        )
        created = graph.request(
            "Create app registration", "applications", "POST", config.registration()
        )
        app_id = identifier(created["appId"])
        # Save immediately: a later permission failure must not trigger another create.
        save(config.environment, app_id)
    else:
        require(
            len(matches) <= 1 and all(m["appId"] == app_id for m in matches),
            "Ambiguous or conflicting hub registration.",
        )
    app = graph.request(
        "Read hub registration",
        f"applications(appId='{app_id}')?$select=id,appId,tags,signInAudience,appRoles,web,spa,publicClient,passwordCredentials",
    )
    web = app["web"]
    require(
        app["appId"] == app_id
        and config.tag in app["tags"]
        and app["signInAudience"] == "AzureADMyOrg"
        and web["redirectUris"] == [config.callback]
        and web["implicitGrantSettings"]["enableIdTokenIssuance"] is True
        and web["implicitGrantSettings"]["enableAccessTokenIssuance"] is False
        and not app["spa"]["redirectUris"]
        and not app["publicClient"]["redirectUris"]
        and not app["passwordCredentials"],
        "Registration binding, audience, callback or sign-in flow differs from the plan.",
    )
    validate_role(app, config)
    return app


def enterprise_app(graph, config, app_id):
    query = urlencode(
        {
            "$filter": f"appId eq '{app_id}'",
            "$select": "id,appId,appOwnerOrganizationId,servicePrincipalType,appRoles,accountEnabled,appRoleAssignmentRequired",
        }
    )

    def read():
        matches = graph.list(
            "Find enterprise application", f"servicePrincipals?{query}"
        )
        require(len(matches) <= 1, "Multiple service principals for this registration.")
        return matches[0] if matches else None

    sp = read()
    if not sp:
        graph.request(
            "Create enterprise application",
            "servicePrincipals",
            "POST",
            {"appId": app_id, "appRoleAssignmentRequired": True},
        )
    if not sp or not sp["appRoles"]:

        def replicated():
            current = read()
            return current if current and current["appRoles"] else None

        sp = wait_for(replicated, "Enterprise application or role not replicated yet.")
    require(
        sp["appId"] == app_id
        and sp["appOwnerOrganizationId"] == config.tenant
        and sp["servicePrincipalType"] == "Application"
        and sp["accountEnabled"] is True
        and sp["appRoleAssignmentRequired"] is True,
        "Enterprise application tenant, type or assignment policy mismatch.",
    )
    validate_role(sp, config)
    return identifier(sp["id"])


def owners(graph, path, owner):
    current = graph.list("Read application owners", f"{path}/owners?$select=id")
    require(
        all(o["id"] == owner for o in current), "Conflicting application ownership."
    )
    return bool(current)


def assignments(graph, path, sp_id, role_id):
    result = {}
    for grant in graph.list("Read assignments", path):
        require(
            grant["resourceId"] == sp_id, "Assignment belongs to a different resource."
        )
        if grant["appRoleId"] != role_id:
            continue
        require(
            grant["principalType"] == "User", "Unexpected non-user Presenter grant."
        )
        user = identifier(grant["principalId"])
        require(user not in result, "Duplicate Presenter assignment.")
        # Graph assignment IDs are opaque strings, not directory object UUIDs.
        grant_id = grant["id"]
        require(
            isinstance(grant_id, str) and grant_id not in ("", ".", ".."),
            "Invalid grant reference.",
        )
        result[user] = quote(grant_id, safe="")
    return result


def reconcile(graph, config, save):
    for user in sorted(config.presenters):
        target = graph.request(
            "Verify presenter", f"users/{user}?$select=id,accountEnabled"
        )
        require(
            target["id"] == user and target["accountEnabled"] is True,
            "Invalid or disabled presenter.",
        )

    app = application(graph, config, save)
    app_path = f"applications/{identifier(app['id'])}"
    owns_app = owners(graph, app_path, config.owner)
    sp_id = enterprise_app(graph, config, app["appId"])
    sp_path = f"servicePrincipals/{sp_id}"
    owns_sp = owners(graph, sp_path, config.owner)
    path = f"{sp_path}/appRoleAssignedTo"
    current = assignments(graph, path, sp_id, config.role_id)

    for entity, owned in [(app_path, owns_app), (sp_path, owns_sp)]:
        if not owned:
            graph.request(
                "Set application owner",
                f"{entity}/owners/$ref",
                "POST",
                {"@odata.id": GRAPH + "directoryObjects/" + config.owner},
            )
            wait_for(
                lambda entity=entity: owners(graph, entity, config.owner),
                "Owner not replicated yet.",
            )

    for user in sorted(current.keys() - config.presenters):
        graph.request("Remove Presenter", f"{path}/{current[user]}", "DELETE")
    for user in sorted(config.presenters - current.keys()):
        graph.request(
            "Grant Presenter",
            path,
            "POST",
            {"principalId": user, "resourceId": sp_id, "appRoleId": config.role_id},
        )
    wait_for(
        lambda: (
            assignments(graph, path, sp_id, config.role_id).keys() == config.presenters
        ),
        "Presenter read-back does not match the configured list.",
    )


def save_environment_value(environment, key, value):
    require("\n" not in value and "\r" not in value, "Invalid environment value.")
    result = subprocess.run(
        [
            "azd",
            "env",
            "set",
            "--environment",
            environment,
            "--file",
            "/dev/stdin",
            "--no-prompt",
        ],
        input=f"{key}={value}\n",
        text=True,
        capture_output=True,
        check=False,
    )
    require(
        result.returncode == 0,
        f"Could not persist {key} in the private environment.",
    )


def save_app_id(environment, app_id):
    save_environment_value(environment, "HUB_ENTRA_APP_ID", app_id)


def run(*, read_only=False):
    config = Config.from_env(os.environ)
    if read_only:
        require(config.app_id, "Deployment requires an existing directory binding.")
    account = subprocess.run(
        ["az", "account", "show", "--output", "json", "--only-show-errors"],
        capture_output=True,
        text=True,
        check=False,
    )
    require(account.returncode == 0, "Sign in with the Azure CLI first.")
    active = json.loads(account.stdout)
    require(
        active["tenantId"] == config.tenant and active["user"]["type"] == "user",
        "Select a delegated Azure CLI user in the configured tenant.",
    )
    os.environ["AZURE_TOKEN_CREDENTIALS"] = "AzureCliCredential"
    logging.getLogger("azure").setLevel(logging.CRITICAL)
    with DefaultAzureCredential(require_envvar=True) as credential:
        graph = Graph(credential, read_only=read_only)
        reconcile(graph, config, save_app_id)
        print(
            f"Directory verified: {len(config.presenters)} presenter(s), {graph.writes} write(s)."
        )


if __name__ == "__main__":
    try:
        run()
    except ProvisionError as error:
        sys.exit(str(error))
    except (OSError, KeyError, TypeError, ValueError):
        sys.exit(
            "Directory provisioning failed. Check CLI availability and response format."
        )
