"""Check the compiled ARM contract without a login or a deployment."""

import json
import os
import subprocess
import unittest
from pathlib import Path

INFRA = Path(__file__).resolve().parents[1]


def compile_parameters(**overrides):
    inputs = {
        "AZURE_ENV_NAME": "validation",
        "AZURE_LOCATION": "switzerlandnorth",
        "AZURE_PRINCIPAL_ID": "not-a-real-principal",
        "HUB_BUDGET_EMAIL": "validation@example.invalid",
        "HUB_BUDGET_START": "2026-01-01",
        "HUB_BUDGET_AMOUNT": "1000",
        "HUB_MODEL_CAPACITY": "10",
    }
    return subprocess.run(
        ["bicep", "build-params", "main.bicepparam", "--stdout", "--no-restore"],
        cwd=INFRA,
        check=False,
        env={**os.environ, **inputs, **overrides},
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
        self.assertLess(alert["threshold"], 100)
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
