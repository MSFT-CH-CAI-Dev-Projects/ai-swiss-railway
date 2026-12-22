targetScope = 'subscription'

@minLength(1)
param environmentName string

@description('HUB-015: the environment selects the location, restricted to the approved region.')
@allowed(['switzerlandnorth'])
param location string

@description('The signed-in developer builds the image and runs local evaluations.')
@secure()
@minLength(1)
param operatorId string

@secure()
@minLength(5)
param budgetEmail string

@description('HUB-016: monthly amount in billing currency. Check the CHF equivalent before provisioning.')
@minValue(1)
@maxValue(1000)
param budgetAmount int

@description('First day of the initial billing month, YYYY-MM-01. Keep stable on reprovision.')
@minLength(10)
@maxLength(10)
param budgetStart string

@minValue(1)
param modelCapacity int

var resourceToken = uniqueString(subscription().id, environmentName, location)
@description('Decision 0004: every resource group of the hub is named rg-railway-hub-<environment>.')
var groupName = 'rg-railway-hub-${environmentName}'
var tags = {
  'azd-env-name': environmentName
}

module group 'br/public:avm/res/resources/resource-group:0.4.4' = {
  name: 'hub-group-${resourceToken}'
  params: {
    name: groupName
    location: location
    tags: tags
    enableTelemetry: false
  }
}

module regional './regional.bicep' = {
  name: 'hub-base-${resourceToken}'
  scope: resourceGroup(groupName)
  dependsOn: [group]
  params: {
    location: location
    resourceToken: resourceToken
    tags: tags
    operatorId: operatorId
    budgetEmail: budgetEmail
    budgetAmount: budgetAmount
    budgetStart: budgetStart
    modelCapacity: modelCapacity
  }
}

output AZURE_RESOURCE_GROUP string = groupName
output AZURE_CONTAINER_REGISTRY_NAME string = regional.outputs.registryName
output AZURE_CONTAINER_REGISTRY_ENDPOINT string = regional.outputs.registryEndpoint
output AZURE_CONTAINER_ENVIRONMENT_NAME string = regional.outputs.environmentName
output HUB_CONTAINER_APP_NAME string = 'ca-hub-${resourceToken}'
output HUB_ENVIRONMENT_DOMAIN string = regional.outputs.environmentDomain
output HUB_IMAGE_REPOSITORY string = regional.outputs.imageRepository
output HUB_IDENTITY_NAME string = regional.outputs.identityName
output AZURE_AI_ACCOUNT_NAME string = regional.outputs.aiAccountName
output AZURE_OPENAI_DEPLOYMENT_NAME string = regional.outputs.modelDeployment
