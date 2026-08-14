targetScope = 'subscription'

@minLength(1)
@maxLength(32)
@description('Name of the Azure Developer CLI environment.')
param environmentName string

@description('Primary Azure region for the review environment.')
param location string = 'westus3'

@description('Email address for review-environment cost notifications.')
param budgetContactEmail string

@description('Monthly review-environment cost threshold in USD.')
param budgetAmount int = 75

@description('First day of the budget period.')
param budgetStartDate string = utcNow('yyyy-MM-01')

@description('Tags applied to all resources.')
param tags object = {
  'azd-env-name': environmentName
  application: 'ttb-label-verifier'
  environment: 'review'
  workload: 'take-home-prototype'
}

var resourceToken = toLower(uniqueString(subscription().id, environmentName, location))
var resourceGroupName = 'rg-ttb-label-${environmentName}'

resource resourceGroup 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: resourceGroupName
  location: location
  tags: tags
}

module reviewBudget 'modules/budget.bicep' = {
  name: 'ttb-review-budget'
  scope: resourceGroup
  params: {
    amount: budgetAmount
    contactEmail: budgetContactEmail
    startDate: budgetStartDate
  }
}

module application 'modules/application.bicep' = {
  name: 'ttb-label-verifier-application'
  scope: resourceGroup
  params: {
    location: location
    resourceToken: resourceToken
    tags: tags
  }
}

output AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT string = application.outputs.documentIntelligenceEndpoint
output AZURE_OPENAI_DEPLOYMENT string = application.outputs.openAiDeployment
output AZURE_OPENAI_ENDPOINT string = application.outputs.openAiEndpoint
output SERVICE_WEB_NAME string = application.outputs.webAppName
output SERVICE_WEB_URI string = application.outputs.webAppUri
