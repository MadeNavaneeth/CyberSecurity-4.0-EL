const { defineConfig } = require('cypress')

module.exports = defineConfig({
  video: false,
  e2e: {
    baseUrl: 'http://localhost:8080',
    supportFile: false,
    specPattern: 'tests/e2e/**/*.cy.js',
    defaultCommandTimeout: 10000
  }
})
