using './hub.bicep'

param environmentName = readEnvironmentVariable('AZURE_ENV_NAME')
param location = readEnvironmentVariable('AZURE_LOCATION')
param appName = readEnvironmentVariable('HUB_CONTAINER_APP_NAME')
param managedEnvironmentName = readEnvironmentVariable('AZURE_CONTAINER_ENVIRONMENT_NAME')
param registryName = readEnvironmentVariable('AZURE_CONTAINER_REGISTRY_NAME')
param image = readEnvironmentVariable('HUB_RELEASE_IMAGE')
param identityName = readEnvironmentVariable('HUB_IDENTITY_NAME')
param clientId = readEnvironmentVariable('HUB_ENTRA_APP_ID')
param accountName = readEnvironmentVariable('AZURE_AI_ACCOUNT_NAME')
param deploymentName = readEnvironmentVariable('AZURE_OPENAI_DEPLOYMENT_NAME')
