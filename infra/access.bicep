param registryName string
param repository string
param accountName string
param identityPrincipal string
@secure()
param operatorId string

resource registry 'Microsoft.ContainerRegistry/registries@2025-11-01' existing = {
  name: registryName
}

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: accountName
}

// Public built-in role definitions, not identifiers of any deployment or user.
var tasksContributor = subscriptionResourceId(
  'Microsoft.Authorization/roleDefinitions',
  'fb382eab-e894-4461-af04-94435c366c3f'
)
var repositoryReader = subscriptionResourceId(
  'Microsoft.Authorization/roleDefinitions',
  'b93aa761-3e63-49ed-ac28-beffa264f7ac'
)
var repositoryWriter = subscriptionResourceId(
  'Microsoft.Authorization/roleDefinitions',
  '2a1e307c-b015-4ebd-883e-5b7698a07328'
)
var openAiUser = subscriptionResourceId(
  'Microsoft.Authorization/roleDefinitions',
  '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd'
)

resource build 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: registry
  name: guid(registry.id, operatorId, tasksContributor)
  properties: {
    principalId: operatorId
    principalType: 'User'
    roleDefinitionId: tasksContributor
  }
}

var repositoryCondition = '@Request[Microsoft.ContainerRegistry/registries/repositories:name] StringEqualsIgnoreCase \'${repository}\''
resource push 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: registry
  name: guid(registry.id, operatorId, repositoryWriter)
  properties: {
    principalId: operatorId
    principalType: 'User'
    roleDefinitionId: repositoryWriter
    conditionVersion: '2.0'
    condition: repositoryCondition
  }
}

resource pull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: registry
  name: guid(registry.id, identityPrincipal, repositoryReader)
  properties: {
    principalId: identityPrincipal
    principalType: 'ServicePrincipal'
    roleDefinitionId: repositoryReader
    conditionVersion: '2.0'
    condition: repositoryCondition
  }
}

resource appInference 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: foundry
  name: guid(foundry.id, identityPrincipal, openAiUser)
  properties: {
    principalId: identityPrincipal
    principalType: 'ServicePrincipal'
    roleDefinitionId: openAiUser
  }
}

resource localEvaluation 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: foundry
  name: guid(foundry.id, operatorId, openAiUser)
  properties: {
    principalId: operatorId
    principalType: 'User'
    roleDefinitionId: openAiUser
  }
}
