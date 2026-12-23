param environmentName string
@allowed(['switzerlandnorth'])
param location string
param appName string
param managedEnvironmentName string
param registryName string
param image string
param identityName string
param clientId string
param accountName string
param deploymentName string

@description('Only the post-deploy gate sets this after verifying the internal deployment.')
param external bool = false

resource managedEnvironment 'Microsoft.App/managedEnvironments@2026-01-01' existing = {
  name: managedEnvironmentName
}

resource registry 'Microsoft.ContainerRegistry/registries@2025-11-01' existing = {
  name: registryName
}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' existing = {
  name: identityName
}

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: accountName
}

var port = 8000

module hub 'br/public:avm/res/app/container-app:0.23.1' = {
  name: 'rollout-${appName}'
  params: {
    name: appName
    location: location
    tags: {
      'azd-env-name': environmentName
      'azd-service-name': 'hub'
    }
    enableTelemetry: false
    environmentResourceId: managedEnvironment.id
    workloadProfileName: 'Consumption'
    activeRevisionsMode: 'Single'
    ingressExternal: external
    ingressTargetPort: port
    ingressAllowInsecure: false
    managedIdentities: {
      userAssignedResourceIds: [identity.id]
    }
    registries: [
      {
        server: registry.properties.loginServer
        identity: identity.id
      }
    ]
    containers: [
      {
        name: 'hub'
        image: image
        resources: {
          cpu: json('0.5')
          memory: '1Gi'
        }
        env: [
          { name: 'AZURE_TENANT_ID', value: tenant().tenantId }
          { name: 'HUB_ENTRA_APP_ID', value: clientId }
          { name: 'AZURE_CLIENT_ID', value: identity.properties.clientId }
          { name: 'AZURE_OPENAI_DEPLOYMENT_NAME', value: deploymentName }
          // The backend verifies the endpoint and deployment against this account before any Live call.
          { name: 'HUB_MODEL_ACCOUNT_ID', value: foundry.id }
          {
            name: 'AZURE_OPENAI_ENDPOINT'
            value: uri(foundry.properties.endpoints['OpenAI Language Model Instance API'], '/openai/v1/')
          }
        ]
        probes: [
          for probe in ['Startup', 'Readiness', 'Liveness']: {
            type: probe
            tcpSocket: { port: port }
            periodSeconds: 5
            failureThreshold: probe == 'Startup' ? 10 : 3
          }
        ]
      }
    ]
    scaleSettings: {
      minReplicas: 0
      maxReplicas: 2
      rules: [
        {
          name: 'http'
          http: { metadata: { concurrentRequests: '10' } }
        }
      ]
    }
    authConfig: {
      platform: { enabled: true }
      globalValidation: {
        unauthenticatedClientAction: 'RedirectToLoginPage'
        redirectToProvider: 'azureactivedirectory'
        excludedPaths: []
      }
      httpSettings: { requireHttps: true }
      identityProviders: {
        azureActiveDirectory: {
          enabled: true
          registration: {
            clientId: clientId
            openIdIssuer: '${environment().authentication.loginEndpoint}${tenant().tenantId}/v2.0'
          }
          validation: { allowedAudiences: [clientId] }
        }
      }
      login: {
        cookieExpiration: {
          convention: 'FixedTime'
          timeToExpiration: '01:00:00'
        }
        tokenStore: { enabled: false }
      }
    }
  }
}
