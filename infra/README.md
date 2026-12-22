# Azure infrastructure

Infrastructure is written in Bicep, with `main.bicep` as the entry point, and deployed with the Azure Developer CLI (`azd`) through `azure.yaml` at the repository root. Keep non-secret deployment parameters here. Document provisioning, configuration, and teardown in [docs](../docs/README.md) once the deployment exists. Do not commit credentials or secrets.
