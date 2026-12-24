import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from urllib.parse import urlencode
from uuid import uuid4

from infra import rollout
from infra.directory.graph import Graph, ProvisionError
from infra.directory.provision import Config


def config():
    owner = str(uuid4())
    return Config(
        "demo",
        "ca-hub-abcdefghijklm",
        "test.switzerlandnorth.azurecontainerapps.io",
        str(uuid4()),
        owner,
        frozenset([owner]),
        str(uuid4()),
    )


class BuildTests(unittest.TestCase):
    def test_staged_build_has_runtime_inputs_not_private_config_or_dev_entry(self):
        with TemporaryDirectory() as context:
            destination = Path(context)
            rollout.stage_context(destination)
            paths = {
                p.relative_to(destination).as_posix()
                for p in destination.rglob("*")
                if p.is_file()
            }
            self.assertIn("infra/Dockerfile", paths)
            self.assertIn("docs/assets/readme-hero.jpg", paths)
            self.assertIn("src/backends/hub-api/src/hub_api/access.py", paths)
            for path in paths:
                self.assertFalse(
                    any(
                        part.startswith(".")
                        or part in {"tests", "node_modules", "directory"}
                        for part in Path(path).parts
                    )
                )
                self.assertNotIn("dev.py", path)

    def test_staged_build_has_runtime_fixtures_but_no_evaluation_data(self):
        with TemporaryDirectory() as context:
            destination = Path(context)
            rollout.stage_context(destination)
            data = {
                p.relative_to(destination).as_posix()
                for p in (destination / "data").rglob("*")
                if p.is_file()
            }
            self.assertIn("data/synthetic/uc-001/runtime/network.json", data)
            self.assertIn("data/synthetic/uc-001/runtime/cases/A/alert.json", data)
            self.assertIn("data/synthetic/uc-002/runtime/situation.json", data)
            self.assertIn("data/synthetic/uc-002/runtime/drafts/A.json", data)
            self.assertIn("data/synthetic/uc-002/runtime/fixed/B-prime-fr.json", data)
            self.assertIn("data/synthetic/shared/events-0117.json", data)
            for path in data:
                runtime = (
                    "data/synthetic/uc-001/runtime/",
                    "data/synthetic/uc-002/runtime/",
                )
                self.assertTrue(
                    path.startswith(runtime)
                    or path == "data/synthetic/shared/events-0117.json",
                    path,
                )
                self.assertIn(Path(path).suffix, {".json", ".jpg"})

    @patch("infra.rollout.stage_context")
    @patch("infra.rollout.az")
    def test_only_the_current_successful_remote_build_can_supply_the_digest(
        self, az, stage
    ):
        digest = "sha256:" + "a" * 64

        def build(*args):
            self.assertEqual(args[args.index("--source-acr-auth-id") + 1], "[caller]")
            tag = args[args.index("--image") + 1].split(":")[1]
            return {
                "status": "Succeeded",
                "outputImages": [
                    {
                        "registry": "test.azurecr.io",
                        "repository": "hub",
                        "tag": tag,
                        "digest": digest,
                    }
                ],
            }

        az.side_effect = build
        self.assertEqual(
            rollout.build_image("test", "hub", "test.azurecr.io"),
            "test.azurecr.io/hub@" + digest,
        )
        stale = build(*az.call_args.args)
        az.side_effect = None
        for result in [
            stale,
            {"status": "Failed"},
            {"status": "Succeeded", "outputImages": []},
        ]:
            az.return_value = result
            with self.assertRaises(ProvisionError):
                rollout.build_image("test", "hub", "test.azurecr.io")


class GateTests(unittest.TestCase):
    @patch("infra.rollout.az")
    def test_preflight_rejects_wrong_tenant_location_or_budget_before_provision(
        self, az
    ):
        env = {
            "AZURE_SUBSCRIPTION_ID": "test",
            "HUB_TENANT_ID": "demo",
            "AZURE_LOCATION": "switzerlandnorth",
            "HUB_BUDGET_AMOUNT": "1000",
        }
        az.return_value = {"id": "test", "tenantId": "demo", "user": {"type": "user"}}
        rollout.preflight(env)
        for change in (
            {"HUB_TENANT_ID": "other"},
            {"AZURE_SUBSCRIPTION_ID": "other"},
            {"AZURE_LOCATION": "other"},
            {"HUB_BUDGET_AMOUNT": "1001"},
            {"HUB_BUDGET_AMOUNT": "0"},
        ):
            with self.subTest(change=change), self.assertRaises(ProvisionError):
                rollout.preflight({**env, **change})
        for call in az.call_args_list:
            self.assertEqual(call.args, ("account", "show"))

    @patch("infra.rollout.time.sleep")
    def test_arm_success_does_not_promote_a_still_starting_revision(self, sleep):
        release = Mock()
        starting = {
            "provisioningState": "Succeeded",
            "latestRevisionName": "new",
            "latestReadyRevisionName": "old",
        }
        ready = {**starting, "latestReadyRevisionName": "new"}
        release.app.return_value = ready
        self.assertEqual(rollout.Rollout.wait_until_ready(release, starting), ready)
        sleep.assert_called_once()
        release.app.return_value = starting
        with self.assertRaisesRegex(ProvisionError, "did not become ready"):
            rollout.Rollout.wait_until_ready(release, starting)

    @patch("infra.rollout.verify_auth")
    @patch("infra.rollout.az")
    def test_cli_location_and_flat_auth_response(self, az, verify_auth):
        c = config()
        env = {
            "AZURE_ENV_NAME": c.environment,
            "AZURE_LOCATION": "switzerlandnorth",
            "AZURE_SUBSCRIPTION_ID": "test",
            "AZURE_RESOURCE_GROUP": "rg-railway-hub-demo",
            "HUB_BUDGET_AMOUNT": "1000",
            "AZURE_CONTAINER_ENVIRONMENT_NAME": "environment",
            "AZURE_CONTAINER_REGISTRY_NAME": "registry",
            "AZURE_CONTAINER_REGISTRY_ENDPOINT": "test.azurecr.io",
            "AZURE_AI_ACCOUNT_NAME": "account",
            "AZURE_OPENAI_DEPLOYMENT_NAME": "model",
            "HUB_IMAGE_REPOSITORY": c.name.removeprefix("ca-"),
            "HUB_CONTAINER_APP_NAME": c.name,
            "HUB_ENVIRONMENT_DOMAIN": c.domain,
            "HUB_TENANT_ID": c.tenant,
            "HUB_OWNER_ID": c.owner,
            "HUB_PRESENTER_IDS": c.owner,
            "HUB_ENTRA_APP_ID": c.app_id,
        }
        tags = {"azd-env-name": c.environment}
        auth = {"platform": {"enabled": True}}
        az.side_effect = [
            {"id": "test", "tenantId": c.tenant, "user": {"type": "user"}},
            {
                "id": "environment",
                "location": "Switzerland North",
                "tags": tags,
                "properties": {"defaultDomain": c.domain},
            },
            {
                "loginServer": "test.azurecr.io",
                "tags": tags,
                "location": "switzerlandnorth",
            },
            auth,
        ]
        release = rollout.Rollout(env)
        image = f"{release.server}/{release.repository}@sha256:" + "a" * 64
        app = {
            "provisioningState": "Succeeded",
            "latestReadyRevisionName": "current",
            "latestRevisionName": "current",
            "template": {
                "scale": {"minReplicas": 0, "maxReplicas": 2},
                "containers": [
                    {
                        "image": image,
                        "env": [
                            {"name": "AZURE_TENANT_ID", "value": c.tenant},
                            {"name": "HUB_ENTRA_APP_ID", "value": c.app_id},
                            {"name": "AZURE_CLIENT_ID", "value": str(uuid4())},
                        ],
                    },
                ],
            },
            "configuration": {
                "activeRevisionsMode": "Single",
                "ingress": {
                    "targetPort": 8000,
                    "allowInsecure": False,
                    "external": False,
                },
            },
        }
        release.verify(app, external=False, image=image)
        verify_auth.assert_called_once_with(auth, c)
        with self.assertRaises(ProvisionError):
            release.check_digest("test.azurecr.io/other@sha256:" + "b" * 64)

    @patch("infra.rollout.az")
    def test_swiss_resource_does_not_make_a_zonal_or_global_model_regional(self, az):
        release = Mock(location="switzerlandnorth", config=config())
        account = {
            "id": "account",
            "location": release.location,
            "tags": {"azd-env-name": release.config.environment},
            "properties": {"disableLocalAuth": True},
        }
        model = {"name": "gpt-5.1", "version": "2025-11-13"}
        for sku in ("Standard", "DataZoneStandard", "GlobalStandard"):
            az.side_effect = [
                account,
                {"sku": {"name": sku}, "properties": {"model": model}},
            ]
            if sku == "Standard":
                rollout.Rollout.verify_model(release)
                self.assertEqual(release.account_id, "account")
            else:
                with self.subTest(sku=sku), self.assertRaises(ProvisionError):
                    rollout.Rollout.verify_model(release)

    @patch("infra.rollout.wake")
    @patch("infra.rollout.time.sleep")
    @patch("infra.rollout.az")
    def test_new_revision_must_confirm_its_model_binding_at_startup(
        self, az, sleep, wake
    ):
        release = rollout.Rollout.__new__(rollout.Rollout)
        release.app_args = ()
        release.model = "model"
        release.account_id = "/accounts/account"
        account = {"name": "HUB_MODEL_ACCOUNT_ID", "value": "/Accounts/account"}
        deployment = {"name": "AZURE_OPENAI_DEPLOYMENT_NAME", "value": "model"}
        container = {"env": [account, deployment]}
        app = {
            "latestReadyRevisionName": "new",
            "template": {"containers": [container]},
        }
        origin = "https://example.invalid"
        running = [{"name": "replica", "properties": {"runningState": "Running"}}]
        started = "INFO:     Application startup complete.\n"
        verified = "INFO:     MODEL_BINDING_VERIFIED\n" + started
        # A scaled-in revision is woken, and a still-importing app is read again.
        importing = "INFO:     Started server process\n"
        az.side_effect = [[], running, importing, running, verified]
        release.verify_startup(app, origin)
        wake.assert_called_once_with(origin)
        args = az.call_args.args
        self.assertEqual(args[:3], ("containerapp", "logs", "show"))
        for flag, value in (
            ("--revision", "new"),
            ("--replica", "replica"),
            ("--container", "hub"),
            ("--follow", "false"),
        ):
            self.assertEqual(args[args.index(flag) + 1], value)
        self.assertEqual(az.call_args.kwargs, {"parse": False})
        for log in (
            "WARNING:  MODEL_BINDING_FAILED MODEL_REGION_MISMATCH\n" + started,
            "WARNING:  MODEL_NOT_CONFIGURED\n" + started,
            "WARNING:  UC001_FIXTURES_UNAVAILABLE\n" + verified,
            "WARNING:  SHARED_FIXTURES_UNAVAILABLE\n" + verified,
            started,
        ):
            az.side_effect = [running, log]
            with (
                self.subTest(log=log),
                self.assertRaisesRegex(ProvisionError, "at startup"),
            ):
                release.verify_startup(app, origin)
        az.side_effect = None
        az.return_value = []
        with self.assertRaisesRegex(ProvisionError, "at startup"):
            release.verify_startup(app, origin)
        for bindings in (
            [deployment],
            [account, {**deployment, "value": "other"}],
            [{**account, "value": "/accounts/other"}, deployment],
        ):
            container["env"] = bindings
            with (
                self.subTest(bindings=bindings),
                self.assertRaisesRegex(ProvisionError, "account and deployment"),
            ):
                release.verify_startup(app, origin)

    @patch("infra.rollout.verify_auth")
    @patch("infra.rollout.az")
    def test_release_requires_the_easy_auth_app_not_the_managed_identity(
        self, az, verify_auth
    ):
        c = config()
        release = rollout.Rollout.__new__(rollout.Rollout)
        release.config = c
        release.server = "test.azurecr.io"
        release.repository = "hub"
        release.app_args = ()
        release.image = "test.azurecr.io/hub@sha256:" + "a" * 64
        tenant = {"name": "AZURE_TENANT_ID", "value": c.tenant}
        identity = {"name": "AZURE_CLIENT_ID", "value": str(uuid4())}
        audience = {"name": "HUB_ENTRA_APP_ID", "value": c.app_id}
        container = {"image": release.image, "env": [tenant, identity, audience]}
        app = {
            "configuration": {
                "activeRevisionsMode": "Single",
                "ingress": {"external": False, "targetPort": 8000},
            },
            "template": {
                "containers": [container],
                "scale": {"minReplicas": 0, "maxReplicas": 2},
            },
            "provisioningState": "Succeeded",
            "latestReadyRevisionName": "new",
            "latestRevisionName": "new",
        }
        release.verify(app, external=False, image=release.image)
        with self.assertRaises(ProvisionError):
            release.verify(
                app, external=False, image=release.image.replace("a" * 64, "b" * 64)
            )
        for bindings in (
            [tenant, audience],
            [tenant, audience, {**identity, "value": c.app_id}],
        ):
            container["env"] = bindings
            with self.assertRaisesRegex(ProvisionError, "managed identity"):
                release.verify(app, external=False, image=release.image)
        for bindings in (
            [tenant, identity],
            [tenant, identity, {**audience, "value": identity["value"]}],
            [identity, audience],
            [tenant, identity, audience, audience],
        ):
            container["env"] = bindings
            with self.assertRaisesRegex(ProvisionError, "backend and Easy Auth"):
                release.verify(app, external=False, image=release.image)

    def test_read_only_directory_preflight_cannot_apply_changes(self):
        credential = Mock()
        with self.assertRaises(ProvisionError):
            Graph(credential, read_only=True).request(
                "Grant Presenter", "unused", "POST", {}
            )
        credential.get_token.assert_not_called()

    def test_disabled_auth_wrong_audience_or_excluded_route_blocks_promotion(self):
        c = config()
        provider = {
            "enabled": True,
            "registration": {
                "clientId": c.app_id,
                "openIdIssuer": f"https://login.microsoftonline.com/{c.tenant}/v2.0",
            },
            "validation": {"allowedAudiences": [c.app_id]},
        }
        auth = {
            "platform": {"enabled": True},
            "identityProviders": {"azureActiveDirectory": provider},
            "globalValidation": {
                "unauthenticatedClientAction": "RedirectToLoginPage",
                "redirectToProvider": "azureactivedirectory",
            },
            "login": {
                "cookieExpiration": {
                    "convention": "FixedTime",
                    "timeToExpiration": "01:00:00",
                }
            },
            "httpSettings": {"requireHttps": True},
        }
        rollout.verify_auth(auth, c)
        for part, override in [
            (auth["platform"], {"enabled": False}),
            (auth["globalValidation"], {"excludedPaths": ["/api"]}),
            (
                auth["globalValidation"],
                {"unauthenticatedClientAction": "AllowAnonymous"},
            ),
            (provider["registration"], {"openIdIssuer": "other"}),
            (provider["validation"], {"allowedAudiences": [c.app_id, "other"]}),
            (provider, {"enabled": False}),
            (auth["login"]["cookieExpiration"], {"timeToExpiration": "02:00:00"}),
            (
                auth["identityProviders"],
                {"customOpenIdConnectProviders": {"extra": {"enabled": True}}},
            ),
        ]:
            with patch.dict(part, override), self.assertRaises(ProvisionError):
                rollout.verify_auth(auth, c)

    @patch("infra.rollout.az")
    @patch("infra.rollout.provision.run")
    def test_failed_preflight_or_protection_check_keeps_ingress_internal(
        self, directory, az
    ):
        release = Mock()
        release.config = config()
        release.previous = "none"
        release.app.return_value = {"configuration": {"ingress": {"external": True}}}
        directory.side_effect = ProvisionError("Directory drift")
        with self.assertRaises(ProvisionError):
            rollout.Rollout.prepare(release)
        release.restrict.assert_called_once()
        az.assert_not_called()
        release.restrict.reset_mock()
        with self.assertRaises(ProvisionError):
            rollout.Rollout.publish(release)
        release.restrict.assert_called_once()
        release.deploy.assert_not_called()
        az.assert_not_called()

    @patch("infra.rollout.provision.run")
    @patch("infra.rollout.verify_challenge")
    def test_failed_public_challenge_or_startup_restores_previous_image_internally(
        self, challenge, directory
    ):
        for failing in ("challenge", "startup"):
            directory.reset_mock()
            challenge.reset_mock(side_effect=True)
            release = Mock()
            release.config = config()
            release.image = "new"
            release.previous = "old"
            host = f"{release.config.name}.{release.config.domain}"
            release.deploy.return_value = {"configuration": {"ingress": {"fqdn": host}}}
            if failing == "challenge":
                challenge.side_effect = ProvisionError("Gate failed")
            else:
                release.verify_startup.side_effect = ProvisionError("Gate failed")
            with (
                self.subTest(failing=failing),
                self.assertRaisesRegex(ProvisionError, "Gate failed"),
            ):
                rollout.Rollout.publish(release)
            directory.assert_called_once_with(read_only=True)
            release.restrict.assert_called_once()
            if failing == "startup":
                release.verify_startup.assert_called_once_with(
                    release.deploy.return_value, f"https://{host}"
                )
            self.assertEqual(
                [
                    (call.args[0], call.kwargs["external"])
                    for call in release.deploy.call_args_list
                ],
                [("new", True), ("old", False)],
            )

    @patch("infra.rollout.requests.get")
    def test_signed_out_page_and_api_must_both_challenge(self, get):
        challenge = Mock(status_code=302, headers={"Location": "/.auth/login/aad"})
        get.side_effect = [challenge, Mock(status_code=200, headers={})]
        with self.assertRaises(ProvisionError):
            rollout.verify_challenge("https://example.invalid", config())
        self.assertEqual(get.call_args.args[0], "https://example.invalid/api/demos")
        self.assertFalse(get.call_args.kwargs["allow_redirects"])

    @patch("infra.rollout.time.sleep")
    @patch("infra.rollout.requests.get")
    def test_ingress_propagates_before_browser_redirect_and_native_api_denial(
        self, get, sleep
    ):
        c = config()
        query = urlencode(
            {
                "client_id": c.app_id,
                "redirect_uri": c.callback,
                "response_type": "id_token",
            }
        )
        authorize = f"https://login.microsoftonline.com/{c.tenant}/oauth2/v2.0/authorize?{query}"
        get.side_effect = [
            Mock(status_code=404),
            Mock(status_code=302, headers={"Location": "/.auth/login/aad"}),
            Mock(status_code=401),
            Mock(status_code=302, headers={"Location": authorize}),
        ]
        rollout.verify_challenge("https://example.invalid", c)
        sleep.assert_called_once()
        self.assertEqual(get.call_args_list[0].kwargs["headers"]["Accept"], "text/html")

    @patch("infra.rollout.requests.get")
    def test_native_denials_do_not_replace_the_entra_login_check(self, get):
        get.side_effect = [
            Mock(status_code=401),
            Mock(status_code=401),
            Mock(
                status_code=302, headers={"Location": "https://example.invalid/other"}
            ),
        ]
        with self.assertRaises(ProvisionError):
            rollout.verify_challenge("https://example.invalid", config())
