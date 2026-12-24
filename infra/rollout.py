"""azd hooks for a remote build, internal revision and verified HTTPS rollout."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urljoin, urlsplit
from uuid import uuid4

import requests

from .directory import provision
from .directory.graph import ProvisionError
from .directory.provision import Config, require, save_environment_value

ROOT = Path(__file__).resolve().parents[1]


def preflight(env):
    account = az("account", "show")
    require(
        account["id"] == env["AZURE_SUBSCRIPTION_ID"]
        and account["tenantId"] == env["HUB_TENANT_ID"]
        and account["user"]["type"] == "user",
        "Select the intended subscription and a delegated user in the demo tenant.",
    )
    require(
        env["AZURE_LOCATION"] == "switzerlandnorth"
        and 0 < int(env["HUB_BUDGET_AMOUNT"]) <= 1000,
        "Check the approved Swiss location and budget in billing currency.",
    )


def az(*args, parse=True):
    output = ("--output", "json") if parse else ()
    result = subprocess.run(
        ["az", *args, "--only-show-errors", *output],
        capture_output=True,
        text=True,
        check=False,
        cwd=ROOT,
    )
    if result.returncode:
        # CLI errors can contain tenant details, object IDs and signed URLs.
        raise ProvisionError(f"Azure operation failed: az {' '.join(args[:2])}.")
    if not parse:
        return result.stdout
    return json.loads(result.stdout) if result.stdout.strip() else None


def wake(origin):
    """Send one unsigned request; Easy Auth denies it, but a replica starts."""
    try:
        requests.get(
            origin + "/api/demos",
            headers={"Accept": "application/json"},
            timeout=60,
            allow_redirects=False,
        )
    except requests.RequestException:
        pass


def stage_context(destination):
    """Send only tracked files explicitly allowed by the root build recipe."""
    rules = (ROOT / ".dockerignore").read_text().splitlines()
    require(rules and rules[0] == "**", "Build context must be deny-by-default.")
    tracked = set(
        subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.split("\0")
    )
    for rule in rules[1:]:
        require(
            rule.startswith("!")
            and len(rule) > 1
            and not Path(rule[1:]).is_absolute()
            and ".." not in rule,
            "Unsupported build allowlist rule.",
        )
        for source in ROOT.glob(rule[1:]):
            relative = source.relative_to(ROOT)
            if relative.as_posix() not in tracked:
                continue
            require(
                source.is_file()
                and source.resolve() == source
                and not any(
                    part.startswith(".") or part == "tests" for part in relative.parts
                )
                and not source.name.endswith(
                    (".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx")
                ),
                "Unsafe build input. Review .dockerignore.",
            )
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    require((destination / "infra/Dockerfile").is_file(), "Build recipe is missing.")


def build_image(registry, repository, server):
    tag = uuid4().hex
    with TemporaryDirectory(prefix="hub-build-") as context:
        stage_context(Path(context))
        result = az(
            "acr",
            "build",
            "--registry",
            registry,
            "--source-acr-auth-id",
            "[caller]",
            "--platform",
            "linux/amd64",
            "--file",
            "infra/Dockerfile",
            "--image",
            f"{repository}:{tag}",
            "--no-logs",
            context,
        )
    require(
        result and result.get("status") == "Succeeded", "ACR build did not succeed."
    )
    outputs = result.get("outputImages") or []
    require(len(outputs) == 1, "ACR did not return a single image.")
    image = outputs[0]
    require(
        image["registry"] == server
        and image["repository"] == repository
        and image["tag"] == tag
        and re.fullmatch(r"sha256:[0-9a-f]{64}", image["digest"]),
        "Unexpected ACR build output.",
    )
    return f"{server}/{repository}@{image['digest']}"


def verify_auth(auth, config):
    provider = auth["identityProviders"]["azureActiveDirectory"]
    registration = provider["registration"]
    policy = auth["globalValidation"]
    cookie = auth["login"]["cookieExpiration"]
    require(
        auth["platform"]["enabled"] is True
        and provider["enabled"] is True
        and registration["clientId"] == config.app_id
        and registration["openIdIssuer"]
        == f"https://login.microsoftonline.com/{config.tenant}/v2.0"
        and not registration.get("clientSecretSettingName")
        and provider["validation"]["allowedAudiences"] == [config.app_id]
        and not auth["identityProviders"].get("customOpenIdConnectProviders")
        and not any(
            p and p.get("enabled")
            for name, p in auth["identityProviders"].items()
            if name != "azureActiveDirectory"
        )
        and policy["unauthenticatedClientAction"] == "RedirectToLoginPage"
        and str(policy["redirectToProvider"]).lower() == "azureactivedirectory"
        and not policy.get("excludedPaths")
        and auth["httpSettings"]["requireHttps"] is True
        and cookie["convention"] == "FixedTime"
        and cookie["timeToExpiration"] == "01:00:00"
        and not (auth["login"].get("tokenStore") or {}).get("enabled"),
        "Container Apps authentication differs from the approved configuration.",
    )


def verify_challenge(origin, config):
    for route, accept in (
        ("/", "text/html"),
        ("/api/demos", "application/json"),
        ("/.auth/login/aad", "text/html"),
    ):
        # Public routing can lag the management plane after an ingress change.
        for delay in (0, 2, 4, 8, 15):
            if delay:
                time.sleep(delay)
            try:
                response = requests.get(
                    origin + route,
                    headers={"Accept": accept},
                    timeout=30,
                    allow_redirects=False,
                )
            except requests.RequestException:
                raise ProvisionError(
                    "Unable to verify the HTTPS sign-in challenge."
                ) from None
            if response.status_code not in (404, 502, 503, 504):
                break
        # Easy Auth can deny a native client with 401 even on the root route.
        # Independently require the actual login endpoint to start our Entra flow.
        if route != "/.auth/login/aad" and response.status_code == 401:
            continue
        redirect = urlsplit(urljoin(origin, response.headers.get("Location", "")))
        require(
            response.status_code in (302, 303, 307) and redirect.scheme == "https",
            f"Unexpected sign-in response for {route} (HTTP {response.status_code}).",
        )
        if route != "/.auth/login/aad" and redirect.netloc == urlsplit(origin).netloc:
            require(redirect.path == "/.auth/login/aad", "Unexpected sign-in route.")
            continue
        query = parse_qs(redirect.query)
        require(
            redirect.netloc == "login.microsoftonline.com"
            and redirect.path == f"/{config.tenant}/oauth2/v2.0/authorize"
            and query.get("client_id") == [config.app_id]
            and query.get("response_type") == ["id_token"]
            and query.get("redirect_uri") == [config.callback],
            "Unexpected Entra tenant, app, token flow or callback.",
        )


class Rollout:
    def __init__(self, env):
        preflight(env)
        self.config = Config.from_env(env)
        self.group = env["AZURE_RESOURCE_GROUP"]
        self.registry = env["AZURE_CONTAINER_REGISTRY_NAME"]
        self.server = env["AZURE_CONTAINER_REGISTRY_ENDPOINT"]
        self.repository = env["HUB_IMAGE_REPOSITORY"]
        self.account = env["AZURE_AI_ACCOUNT_NAME"]
        self.model = env["AZURE_OPENAI_DEPLOYMENT_NAME"]
        self.location = env["AZURE_LOCATION"]
        self.image = env.get("HUB_RELEASE_IMAGE")
        self.previous = env.get("HUB_PREVIOUS_IMAGE")
        self.app_args = ("-g", self.group, "-n", self.config.name)
        require(
            self.group == f"rg-railway-hub-{self.config.environment}"
            and self.config.app_id,
            "Select the provisioned railway group and sign-in application.",
        )
        environment = az(
            "containerapp",
            "env",
            "show",
            "-g",
            self.group,
            "-n",
            env["AZURE_CONTAINER_ENVIRONMENT_NAME"],
        )
        self.environment_id = environment["id"]
        registry = az("acr", "show", "-g", self.group, "-n", self.registry)
        require(
            environment["properties"]["defaultDomain"] == self.config.domain
            # Container Apps can return the display name rather than the region slug.
            and all(
                obj["location"].lower().replace(" ", "") == self.location
                for obj in (environment, registry)
            )
            and registry["loginServer"] == self.server
            and self.config.name == f"ca-{self.repository}"
            and all(
                obj["tags"]["azd-env-name"] == self.config.environment
                for obj in (registry, environment)
            ),
            "Deployment target does not match the provisioned environment.",
        )

    def verify_model(self):
        account = az(
            "cognitiveservices", "account", "show", "-g", self.group, "-n", self.account
        )
        deployment = az(
            "cognitiveservices",
            "account",
            "deployment",
            "show",
            "-g",
            self.group,
            "-n",
            self.account,
            "--deployment-name",
            self.model,
        )
        require(
            account["location"].lower().replace(" ", "") == self.location
            and account["tags"]["azd-env-name"] == self.config.environment
            and account["properties"]["disableLocalAuth"] is True
            and deployment["sku"]["name"] == "Standard"
            and deployment["properties"]["model"]["name"] == "gpt-5.1"
            and deployment["properties"]["model"]["version"] == "2025-11-13",
            "Expected the approved Swiss regional pay-per-token deployment.",
        )
        self.account_id = account["id"]

    def verify_startup(self, app, origin):
        """The new revision's own startup check must confirm the model binding."""
        bindings = {
            v["name"]: v.get("value") for v in app["template"]["containers"][0]["env"]
        }
        require(
            (bindings.get("HUB_MODEL_ACCOUNT_ID") or "").lower()
            == self.account_id.lower()
            and bindings.get("AZURE_OPENAI_DEPLOYMENT_NAME") == self.model,
            "The app must call the account and deployment the gate verified.",
        )
        revision = app["latestReadyRevisionName"]
        log = ""
        for attempt in range(36):
            replicas = az(
                "containerapp",
                "replica",
                "list",
                *self.app_args,
                "--revision",
                revision,
            )
            running = [
                r["name"]
                for r in replicas or []
                if r["properties"].get("runningState") == "Running"
            ]
            if running:
                log = az(
                    "containerapp",
                    "logs",
                    "show",
                    *self.app_args,
                    "--revision",
                    revision,
                    "--replica",
                    running[0],
                    "--container",
                    "hub",
                    "--type",
                    "console",
                    "--format",
                    "text",
                    "--tail",
                    "300",
                    "--follow",
                    "false",
                    parse=False,
                )
                if "Application startup complete." in log:
                    break
            elif attempt % 6 == 0:
                wake(origin)
            time.sleep(5)
        # The log holds only codes; never print it, it names the replica.
        require(
            "MODEL_BINDING_VERIFIED" in log
            and not any(
                code in log
                for code in (
                    "MODEL_BINDING_FAILED",
                    "MODEL_NOT_CONFIGURED",
                    "UC001_FIXTURES_UNAVAILABLE",
                    "SHARED_FIXTURES_UNAVAILABLE",
                )
            ),
            "The new revision did not verify its model binding and fixtures at startup.",
        )

    def app(self):
        apps = az("containerapp", "list", "-g", self.group)
        for app in apps:
            if app["name"] == self.config.name:
                require(
                    app["tags"]["azd-env-name"] == self.config.environment
                    and app["tags"]["azd-service-name"] == "hub"
                    and app["properties"]["environmentId"].lower()
                    == self.environment_id.lower(),
                    "Refusing to update an unrelated container app.",
                )
                return app["properties"]
        return None

    def restrict(self):
        az(
            "containerapp",
            "ingress",
            "enable",
            *self.app_args,
            "--type",
            "internal",
            "--target-port",
            "8000",
            "--allow-insecure",
            "false",
        )
        require(
            self.app()["configuration"]["ingress"]["external"] is False,
            "Could not confirm internal ingress. Check the app immediately.",
        )

    def wait_until_ready(self, app):
        # ARM can finish while the preceding revision is still serving traffic.
        for attempt in range(25):
            require(
                app and app["provisioningState"] not in ("Failed", "Canceled"),
                "Container App provisioning failed.",
            )
            if (
                app["provisioningState"] == "Succeeded"
                and app.get("latestReadyRevisionName")
                and app["latestReadyRevisionName"] == app["latestRevisionName"]
            ):
                return app
            if attempt < 24:
                time.sleep(5)
                app = self.app()
        raise ProvisionError("The new revision did not become ready in time.")

    def check_digest(self, image):
        prefix = f"{self.server}/{self.repository}@"
        require(
            image
            and image.startswith(prefix)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", image.removeprefix(prefix)),
            "Expected an immutable image from the provisioned hub repository.",
        )

    def verify(self, app, *, external, image):
        ingress = app["configuration"]["ingress"]
        require(
            ingress["external"] is external
            and not ingress.get("allowInsecure")
            and ingress["targetPort"] == 8000
            and not ingress.get("additionalPortMappings")
            and app["configuration"]["activeRevisionsMode"] == "Single",
            "Unexpected ingress or revision mode.",
        )
        # `az containerapp auth show` returns the properties, not the ARM envelope.
        auth = az("containerapp", "auth", "show", *self.app_args)
        verify_auth(auth, self.config)
        self.check_digest(image)
        template = app["template"]
        require(
            len(template["containers"]) == 1
            and template["containers"][0]["image"] == image
            and template["scale"]["minReplicas"] == 0
            and template["scale"]["maxReplicas"] == 2
            and app["provisioningState"] == "Succeeded"
            and app["latestReadyRevisionName"]
            and app["latestReadyRevisionName"] == app["latestRevisionName"],
            "Expected a ready revision with the verified image and scale limits.",
        )
        bindings = template["containers"][0].get("env") or []
        for name, expected in (
            ("AZURE_TENANT_ID", self.config.tenant),
            ("HUB_ENTRA_APP_ID", self.config.app_id),
        ):
            require(
                [v.get("value") for v in bindings if v["name"] == name] == [expected],
                "The backend and Easy Auth must use the same tenant and application.",
            )
        identities = [
            v.get("value") for v in bindings if v["name"] == "AZURE_CLIENT_ID"
        ]
        require(
            len(identities) == 1
            and identities[0]
            and identities[0] != self.config.app_id,
            "The managed identity must be distinct from the sign-in application.",
        )

    def prepare(self):
        existing = self.app()
        previous = "none"
        try:
            provision.run(read_only=True)
            if existing:
                public = existing["configuration"]["ingress"]["external"]
                previous = existing["template"]["containers"][0]["image"]
                self.verify(existing, external=public, image=previous)
            self.verify_model()
        except (ProvisionError, KeyError, IndexError, TypeError, ValueError, OSError):
            if existing:
                self.restrict()
            raise
        image = build_image(self.registry, self.repository, self.server)
        save_environment_value(self.config.environment, "HUB_PREVIOUS_IMAGE", previous)
        save_environment_value(self.config.environment, "HUB_RELEASE_IMAGE", image)
        print("ACR build succeeded. Passing the immutable image to azd.")

    def deploy(self, image, *, external):
        self.check_digest(image)
        result = az(
            "deployment",
            "group",
            "create",
            "-g",
            self.group,
            "--parameters",
            "infra/hub.bicepparam",
            f"image={image}",
            f"external={str(external).lower()}",
            "--query",
            "properties.provisioningState",
        )
        require(result == "Succeeded", "Container App deployment did not complete.")
        app = self.wait_until_ready(self.app())
        self.verify(app, external=external, image=image)
        return app

    def publish(self):
        app = self.app()
        require(app, "No staged container app found.")
        try:
            self.verify(self.wait_until_ready(app), external=False, image=self.image)
            provision.run(read_only=True)
            self.verify_model()
            published = self.deploy(self.image, external=True)
            host = published["configuration"]["ingress"]["fqdn"]
            require(
                host == urlsplit(self.config.callback).hostname,
                "Unexpected public host.",
            )
            verify_challenge(f"https://{host}", self.config)
            self.verify_startup(published, f"https://{host}")
        except (ProvisionError, KeyError, TypeError, ValueError, OSError):
            self.restrict()
            if self.previous and self.previous not in ("none", self.image):
                self.deploy(self.previous, external=False)
            raise
        print("Model binding verified at the new revision's startup.")
        print("Protected HTTPS ingress verified for the page and API.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["preflight", "prepare", "publish"])
    args = parser.parse_args()
    try:
        if args.phase == "preflight":
            preflight(os.environ)
        elif args.phase == "prepare":
            Rollout(os.environ).prepare()
        else:
            Rollout(os.environ).publish()
    except ProvisionError as exc:
        sys.exit(str(exc))
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError):
        sys.exit(
            "Rollout stopped. Check private configuration, CLI versions and Azure responses."
        )
