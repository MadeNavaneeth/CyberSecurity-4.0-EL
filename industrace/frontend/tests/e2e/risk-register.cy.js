describe('Seeded risk register', () => {
  beforeEach(() => {
    cy.visit('/', {
      onBeforeLoad(window) {
        window.localStorage.setItem('user-lang', 'en')
      }
    })
    cy.get('.landing-heading .workspace-action').click()
    cy.get('#email').type(Cypress.env('DEMO_EMAIL') || 'admin@example.com')
    cy.get('#password_input').type(Cypress.env('DEMO_PASSWORD') || 'Admin@123456!', { log: false })
    cy.get('.login-button').click()
    cy.location('pathname').should('eq', '/risk-register')
    cy.get('.risk-title-link').should('have.length.greaterThan', 0)
  })

  it('filters from the matrix and exports the matching rows', () => {
    cy.get('.risk-matrix-panel summary').click()
    cy.get('button.matrix-cell').should('have.length', 25)
    cy.contains('.risk-matrix-heading [role=radio]', 'After controls').click()
    cy.get('span.matrix-cell').should('have.length', 25)
    cy.contains('.risk-matrix-heading [role=radio]', 'Before controls').click()
    cy.get('button.matrix-cell').eq(4).click()
    cy.get('#risk-list-title').should('be.focused')
    cy.location('search').should('include', 'likelihood=5').and('include', 'impact=5')
    cy.get('.risk-count').should('contain.text', '2 risks')
    cy.get('.risk-actions summary').click()
    cy.get('.risk-actions-menu a').invoke('attr', 'href').then(path => {
      cy.request(path).then(response => {
        expect(response.status).to.eq(200)
        expect(response.headers['content-disposition']).to.contain('risk-register.csv')
        expect(response.body.trim().split(/\r?\n/)).to.have.length(3)
      })
    })
  })

  it('validates a new risk and opens a risk with its history', () => {
    cy.get('.risk-heading button').click()
    cy.get('.risk-entry-dialog button[type=submit]').click()
    cy.get('#risk-entry-form').should('contain.text', 'Select an asset.').and('contain.text', 'Title is required.')
    cy.get('.risk-entry-dialog button[aria-label=Cancel]').click()
    cy.get('.risk-title-link').first().click()
    cy.get('.risk-detail-dialog').should('contain.text', 'Owner')
    cy.contains('.risk-detail-dialog summary', 'Change history').click()
    cy.get('.history-item').should('have.length.greaterThan', 0)
  })
})
