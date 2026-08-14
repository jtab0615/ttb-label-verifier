param amount int
param contactEmail string
param startDate string

resource reviewBudget 'Microsoft.Consumption/budgets@2023-11-01' = {
  name: 'ttb-review-monthly-budget'
  properties: {
    category: 'Cost'
    amount: amount
    timeGrain: 'Monthly'
    timePeriod: {
      startDate: startDate
      endDate: dateTimeAdd(startDate, 'P5Y')
    }
    notifications: {
      Forecasted80Percent: {
        enabled: true
        operator: 'GreaterThan'
        threshold: 80
        thresholdType: 'Forecasted'
        contactEmails: [
          contactEmail
        ]
        contactGroups: []
        contactRoles: []
        locale: 'en-us'
      }
      Actual100Percent: {
        enabled: true
        operator: 'GreaterThan'
        threshold: 100
        thresholdType: 'Actual'
        contactEmails: [
          contactEmail
        ]
        contactGroups: []
        contactRoles: []
        locale: 'en-us'
      }
    }
  }
}
