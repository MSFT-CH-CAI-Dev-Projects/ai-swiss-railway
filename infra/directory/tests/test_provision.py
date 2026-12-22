import unittest
from dataclasses import replace
from unittest.mock import Mock, patch
from uuid import uuid4

from infra.directory.graph import GRAPH, Graph, ProvisionError
from infra.directory.provision import Config, reconcile


def uid():
    return str(uuid4())


class Directory:
    def __init__(self, config):
        self.config = config
        self.app = None
        self.sp = None
        self.owners = {}
        self.grants = []
        self.writes = []
        self.delay = 0

    def request(self, operation, path, method="GET", body=None):
        if method != "GET":
            self.writes.append((method, path))
        if path.startswith("users/"):
            return {"id": path.split("/")[1].split("?")[0], "accountEnabled": True}
        if path == "applications" and method == "POST":
            self.app = {
                **body,
                "id": uid(),
                "appId": uid(),
                "passwordCredentials": [],
                "spa": {"redirectUris": []},
                "publicClient": {"redirectUris": []},
            }
            return self.app
        if path.startswith("applications(appId="):
            return self.app
        if path == "servicePrincipals" and method == "POST":
            self.sp = {
                **body,
                "id": uid(),
                "appOwnerOrganizationId": self.config.tenant,
                "accountEnabled": True,
                "servicePrincipalType": "Application",
                "appRoles": self.app["appRoles"],
            }
            return self.sp
        if path.endswith("/owners/$ref") and method == "POST":
            self.owners[path.removesuffix("/$ref")] = [
                {"id": body["@odata.id"].split("/")[-1]}
            ]
            return {}
        if path.endswith("/appRoleAssignedTo") and method == "POST":
            self.grants.append(
                {**body, "id": "grant_" + uid(), "principalType": "User"}
            )
            return self.grants[-1]
        if method == "DELETE":
            self.grants.remove(
                next(g for g in self.grants if path.endswith("/" + g["id"]))
            )
            return {}
        raise AssertionError(operation)

    def list(self, operation, path):
        if path.startswith("applications?"):
            return [self.app] if self.app else []
        if path.startswith("servicePrincipals?"):
            return [self.sp] if self.sp else []
        if "/owners?" in path:
            return self.owners.get(path.split("?")[0], [])
        if path.endswith("/appRoleAssignedTo"):
            if self.grants and self.delay:
                self.delay -= 1
                return []
            return self.grants
        raise AssertionError(operation)


class ProvisionTests(unittest.TestCase):
    def setUp(self):
        owner = uid()
        self.env = {
            "AZURE_ENV_NAME": "test",
            "AZURE_LOCATION": "switzerlandnorth",
            "HUB_CONTAINER_APP_NAME": "ca-hub-abcdefghijklm",
            "HUB_ENVIRONMENT_DOMAIN": "fixture.switzerlandnorth.azurecontainerapps.io",
            "HUB_TENANT_ID": uid(),
            "HUB_OWNER_ID": owner,
            "HUB_PRESENTER_IDS": owner,
        }
        self.config = Config.from_env(self.env)
        self.graph = Directory(self.config)

    def first_run(self):
        save = Mock()
        reconcile(self.graph, self.config, save)
        save.assert_called_once_with("test", self.graph.app["appId"])
        self.config = replace(self.config, app_id=self.graph.app["appId"])
        self.graph.writes.clear()

    def test_first_run_binds_callback_owner_and_only_named_user_then_reads_only(self):
        self.first_run()
        g = self.graph
        self.assertEqual(g.app["signInAudience"], "AzureADMyOrg")
        self.assertEqual(g.app["web"]["redirectUris"], [self.config.callback])
        self.assertTrue(g.sp["appRoleAssignmentRequired"])
        self.assertEqual(len(g.owners), 2)
        for owners in g.owners.values():
            self.assertEqual(owners, [{"id": self.config.owner}])
        self.assertEqual(
            [grant["principalId"] for grant in g.grants], [self.config.owner]
        )
        reconcile(g, self.config, self.fail)
        self.assertEqual(g.writes, [])

    def test_configuration_rejects_empty_duplicate_or_missing_owner(self):
        for value in ("", uid(), f"{self.config.owner},{self.config.owner}"):
            with self.assertRaises(ProvisionError):
                Config.from_env({**self.env, "HUB_PRESENTER_IDS": value})

    def test_unbound_or_ambiguous_application_stops_before_mutation(self):
        self.first_run()
        with self.assertRaises(ProvisionError):
            reconcile(self.graph, replace(self.config, app_id=None), self.fail)
        with (
            patch.object(
                self.graph, "list", return_value=[self.graph.app, self.graph.app]
            ),
            self.assertRaises(ProvisionError),
        ):
            reconcile(self.graph, self.config, self.fail)
        self.assertEqual(self.graph.writes, [])

    def test_drift_in_binding_ownership_role_or_policy_stops_all_changes(self):
        self.first_run()
        config = replace(self.config, presenters=self.config.presenters | {uid()})
        for obj, field, value in [
            (self.graph.app, "tags", []),
            (self.graph.app["web"], "redirectUris", ["https://example.invalid"]),
            (self.graph.sp, "appOwnerOrganizationId", uid()),
            (self.graph.sp, "appRoleAssignmentRequired", False),
            (self.graph.sp["appRoles"][0], "value", "Other"),
            (self.graph.grants[0], "principalType", "Group"),
            (next(iter(self.graph.owners.values()))[0], "id", uid()),
        ]:
            with self.subTest(field=field), patch.dict(obj, {field: value}):
                with self.assertRaises(ProvisionError):
                    reconcile(self.graph, config, self.fail)
                self.assertEqual(self.graph.writes, [])

    def test_stale_presenter_removed_before_add_without_touching_other_roles(self):
        self.first_run()
        other = {**self.graph.grants[0], "appRoleId": uid(), "id": "unrelated"}
        stale = {**self.graph.grants[0], "principalId": uid(), "id": "old-grant"}
        self.graph.grants.extend([other, stale])
        newcomer = uid()
        config = replace(self.config, presenters=self.config.presenters | {newcomer})
        reconcile(self.graph, config, self.fail)
        self.assertEqual([verb for verb, _ in self.graph.writes], ["DELETE", "POST"])
        self.assertTrue(self.graph.writes[0][1].endswith("/old-grant"))
        self.assertIn(other, self.graph.grants)
        self.assertEqual(self.graph.grants[-1]["principalId"], newcomer)

    @patch("infra.directory.provision.time.sleep")
    def test_read_back_retries_replication_without_replaying_a_write(self, sleep):
        self.graph.delay = 2
        reconcile(self.graph, self.config, Mock())
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(len(self.graph.grants), 1)

    @patch("infra.directory.provision.time.sleep")
    def test_read_back_stops_when_replication_never_converges(self, sleep):
        self.graph.delay = 99
        with self.assertRaisesRegex(ProvisionError, "read-back"):
            reconcile(self.graph, self.config, Mock())
        self.assertEqual(sleep.call_count, 5)

    @patch("infra.directory.graph.requests.request")
    def test_permission_failure_discloses_operation_but_not_response(self, request):
        request.return_value.status_code = 403
        request.return_value.text = "private detail"
        with self.assertRaisesRegex(
            ProvisionError, "Grant Presenter: access denied"
        ) as error:
            Graph(Mock()).request("Grant Presenter", "servicePrincipals", "POST", {})
        self.assertNotIn("private detail", str(error.exception))
        request.assert_called_once()

    @patch("infra.directory.graph.requests.request")
    def test_pagination_is_complete_and_restricted_to_graph(self, request):
        request.return_value.status_code = 200
        request.return_value.json.side_effect = [
            {"value": [1], "@odata.nextLink": GRAPH + "next"},
            {"value": [2]},
            {"value": [], "@odata.nextLink": "https://example.invalid"},
        ]
        graph = Graph(Mock())
        self.assertEqual(graph.list("Read", "first"), [1, 2])
        with self.assertRaises(ProvisionError):
            graph.list("Read", "first")
        self.assertEqual(request.call_count, 3)
