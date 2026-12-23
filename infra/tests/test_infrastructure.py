"""Check the compiled ARM contract without a login or a deployment."""

import json
import os
import subprocess
import unittest
from pathlib import Path

INFRA = Path(__file__).resolve().parents[1]


def compile_parameters(module="main", **overrides):
    inputs = {
        "AZURE_ENV_NAME": "validation",
        "AZURE_LOCATION": "switzerlandnorth",
        "AZURE_PRINCIPAL_ID": "not-a-real-principal",
        "HUB_BUDGET_EMAIL": "validation@example.invalid",
        "HUB_BUDGET_START": "2026-01-01",
        "HUB_BUDGET_AMOUNT": "1000",
        "HUB_MODEL_CAPACITY": "10",
    }
    env = os.environ.copy()
    env.pop("HUB_RELEASE_IMAGE", None)
    return subprocess.run(
        ["bicep", "build-params", f"{module}.bicepparam", "--stdout", "--no-restore"],
        cwd=INFRA,
        check=False,
        env={**env, **inputs, **overrides},
        capture_output=True,
        text=True,
    )


def resources(template):
    items = template["resources"]
    return items.values() if isinstance(items, dict) else items


class InfrastructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        result = compile_parameters()
        if result.returncode:
            raise RuntimeError(result.stderr)
        cls.main = json.loads(json.loads(result.stdout)["templateJson"])
        cls.regional = next(
            r["properties"]["template"]
            for r in resources(cls.main)
            if "resourceToken" in r["properties"]["parameters"]
        )
        cls.modules = [
            {k: v["value"] for k, v in r["properties"]["parameters"].items()}
            for r in resources(cls.regional)
            if r["type"] == "Microsoft.Resources/deployments"
        ]

    def test_resource_group_follows_the_hub_naming(self):
        self.assertEqual(
            self.main["variables"]["groupName"],
            "[format('rg-railway-hub-{0}', parameters('environmentName'))]",
        )

    def test_region_and_model_are_swiss_only(self):
        rejected = compile_parameters(AZURE_LOCATION="northeurope")
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("switzerlandnorth", rejected.stderr)
        for module in self.modules:
            if "location" in module:
                self.assertEqual(module["location"], "[parameters('location')]")
        account = next(m for m in self.modules if "deployments" in m)
        self.assertTrue(account["disableLocalAuth"])
        self.assertTrue(account["deployments"])
        for deployment in account["deployments"]:
            self.assertEqual(deployment["sku"]["name"], "Standard")
            self.assertEqual(deployment["versionUpgradeOption"], "NoAutoUpgrade")

    def test_service_stages_internally_with_auth_and_no_local_credentials(self):
        settings = {
            "HUB_CONTAINER_APP_NAME": "test-app",
            "AZURE_CONTAINER_ENVIRONMENT_NAME": "test-environment",
            "AZURE_CONTAINER_REGISTRY_NAME": "testregistry",
            "HUB_IDENTITY_NAME": "test-identity",
            "HUB_ENTRA_APP_ID": "test-app-id",
            "AZURE_AI_ACCOUNT_NAME": "test-account",
            "AZURE_OPENAI_DEPLOYMENT_NAME": "test-model",
        }
        missing = compile_parameters("hub", **settings)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("HUB_RELEASE_IMAGE", missing.stderr)
        result = compile_parameters(
            "hub",
            **settings,
            HUB_RELEASE_IMAGE="testregistry.azurecr.io/hub@sha256:" + "a" * 64,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        compiled = json.loads(result.stdout)
        app = json.loads(compiled["templateJson"])
        self.assertFalse(app["parameters"]["external"]["defaultValue"])
        self.assertNotIn(
            "external", json.loads(compiled["parametersJson"])["parameters"]
        )
        module = next(iter(resources(app)))
        params = {k: v["value"] for k, v in module["properties"]["parameters"].items()}
        self.assertEqual(params["ingressExternal"], "[parameters('external')]")
        self.assertFalse(params["ingressAllowInsecure"])
        self.assertEqual(params["scaleSettings"]["minReplicas"], 0)
        self.assertEqual(params["scaleSettings"]["maxReplicas"], 2)
        self.assertIn("identity", params["registries"][0])
        self.assertNotIn("secrets", params)
        auth = params["authConfig"]
        self.assertTrue(auth["platform"]["enabled"])
        self.assertTrue(auth["httpSettings"]["requireHttps"])
        self.assertFalse(auth["globalValidation"]["excludedPaths"])
        self.assertEqual(
            auth["globalValidation"]["unauthenticatedClientAction"],
            "RedirectToLoginPage",
        )
        self.assertEqual(
            auth["login"]["cookieExpiration"],
            {
                "convention": "FixedTime",
                "timeToExpiration": "01:00:00",
            },
        )
        provider = auth["identityProviders"]["azureActiveDirectory"]
        self.assertTrue(provider["enabled"])
        self.assertNotIn("clientSecretSettingName", provider["registration"])
        env = {var["name"]: var["value"] for var in params["containers"][0]["env"]}
        self.assertEqual(env["HUB_ENTRA_APP_ID"], provider["registration"]["clientId"])
        self.assertEqual(env["AZURE_TENANT_ID"], "[tenant().tenantId]")
        self.assertNotEqual(env["HUB_ENTRA_APP_ID"], env["AZURE_CLIENT_ID"])
        self.assertIn(
            "Microsoft.CognitiveServices/accounts", env["HUB_MODEL_ACCOUNT_ID"]
        )

    def test_budget_is_scoped_and_private(self):
        for template in (self.main, self.regional):
            for name in ("operatorId", "budgetEmail"):
                self.assertEqual(template["parameters"][name]["type"], "securestring")
        self.assertEqual(self.main["parameters"]["budgetAmount"]["maxValue"], 1000)
        budget = next(
            r
            for r in resources(self.regional)
            if r["type"] == "Microsoft.Consumption/budgets"
        )
        self.assertNotIn("scope", budget)
        self.assertEqual(budget["properties"]["timeGrain"], "Monthly")
        alert = budget["properties"]["notifications"]["actualSpend"]
        self.assertTrue(alert["enabled"])
        self.assertEqual(alert["threshold"], 80)
        self.assertEqual(alert["contactEmails"], ["[parameters('budgetEmail')]"])

    def test_only_platform_events_go_to_the_workspace(self):
        workspace = next(
            r
            for r in resources(self.regional)
            if r["type"] == "Microsoft.OperationalInsights/workspaces"
        )
        self.assertTrue(workspace["properties"]["features"]["disableLocalAuth"])
        environment = next(m for m in self.modules if "appLogsConfiguration" in m)
        self.assertEqual(
            environment["appLogsConfiguration"], {"destination": "azure-monitor"}
        )
        logs = [
            category
            for setting in environment["diagnosticSettings"]
            for category in setting["logCategoriesAndGroups"]
        ]
        self.assertEqual(logs, [{"category": "ContainerAppSystemLogs"}])

    def test_registry_data_access_is_limited_to_the_hub_repository(self):
        registry = next(m for m in self.modules if "acrSku" in m)
        self.assertFalse(registry["acrAdminUserEnabled"])
        self.assertFalse(registry["anonymousPullEnabled"])
        self.assertEqual(registry["roleAssignmentMode"], "AbacRepositoryPermissions")
        access = next(
            r["properties"]["template"]
            for r in resources(self.regional)
            if "operatorId" in r["properties"].get("parameters", {})
        )
        assignments = [
            r["properties"]
            for r in resources(access)
            if "Microsoft.ContainerRegistry/registries" in r["scope"]
        ]
        self.assertCountEqual(
            [(r["principalType"], r["roleDefinitionId"]) for r in assignments],
            [
                ("User", "[variables('tasksContributor')]"),
                ("User", "[variables('repositoryWriter')]"),
                ("ServicePrincipal", "[variables('repositoryReader')]"),
            ],
        )
        for grant in assignments:
            if grant["roleDefinitionId"] != "[variables('tasksContributor')]":
                self.assertEqual(
                    grant["condition"], "[variables('repositoryCondition')]"
                )
                self.assertEqual(grant["conditionVersion"], "2.0")
        self.assertIn(
            "parameters('repository')", access["variables"]["repositoryCondition"]
        )
