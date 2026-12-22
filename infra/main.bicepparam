using './main.bicep'

param environmentName = readEnvironmentVariable('AZURE_ENV_NAME')
param location = readEnvironmentVariable('AZURE_LOCATION')
param operatorId = readEnvironmentVariable('AZURE_PRINCIPAL_ID')
param budgetEmail = readEnvironmentVariable('HUB_BUDGET_EMAIL')
param budgetAmount = int(readEnvironmentVariable('HUB_BUDGET_AMOUNT'))
param budgetStart = readEnvironmentVariable('HUB_BUDGET_START')
param modelCapacity = int(readEnvironmentVariable('HUB_MODEL_CAPACITY', '10'))
