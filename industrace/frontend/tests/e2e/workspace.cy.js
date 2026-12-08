describe('Northstar review workspace', () => {
  function signIn(rememberMe) {
    cy.visit('/login', {
      onBeforeLoad(window) {
        window.localStorage.setItem('user-lang', 'en')
      }
    })
    cy.get('#email').type('reviewer@northstar.example')
    cy.get('#password_input').type(Cypress.env('NORTHSTAR_PASSWORD') || 'Northstar-Demo!46', { log: false })
    if (rememberMe) {
      cy.get('label[for=remember]').click()
      cy.get('#remember').should('be.checked')
    }
    cy.get('.login-button').click()
    cy.location('pathname').should('eq', '/risk-register')
  }

  function openReviewerWorkspace() {
    cy.session('northstar-reviewer', () => signIn(false), {
      validate() {
        cy.request('/api/users/me').its('status').should('eq', 200)
      }
    })
    cy.visit('/risk-register')
  }

  it('keeps a browser-session cookie when Remember me is unchecked', () => {
    signIn(false)
    cy.getCookie('access_token_cookie').then(cookie => {
      expect(cookie.httpOnly).to.eq(true)
      expect(cookie.expiry).to.eq(undefined)
    })
    cy.request('POST', '/api/refresh').its('status').should('eq', 200)
    cy.getCookie('access_token_cookie').then(cookie => expect(cookie.expiry).to.eq(undefined))
  })

  it('persists a checked session, opens the equipment, and clears the session on sign-out', () => {
    signIn(true)
    cy.getCookie('access_token_cookie').its('expiry').should('be.a', 'number')
    cy.request('POST', '/api/refresh').its('status').should('eq', 200)
    cy.getCookie('access_token_cookie').its('expiry').should('be.a', 'number')
    cy.visit('/app')
    cy.contains('.workspace-heading h1', 'Northstar Process Works')
    cy.get('.equipment-link').should('have.length', 4)
    cy.contains('.equipment-link', 'Plant air compressor').click()
    cy.contains('.asset-title', 'Plant air compressor')
    cy.get('.rail-link[href="/app"]').click()
    cy.contains('.dashboard-equipment a', 'View equipment').click()
    cy.location('search').should('include', 'global_search=EQ-')
    cy.contains('.asset-link', 'Boiler feed pump').should('be.visible')
    cy.get('.rail-link[href="/logout"]').click()
    cy.location('pathname').should('eq', '/login')
    cy.getCookie('access_token_cookie').should('be.null')
  })
  it('opens a workspace search result with the keyboard at mobile width', () => {
    cy.viewport('iphone-x')
    openReviewerWorkspace()
    cy.get('.rail-toggle').click()
    cy.contains('button', 'Search workspace').click()
    cy.get('.workspace-search-input').should('have.focus').type('Plant air compressor', { delay: 0 })
    cy.contains('.search-result', 'Plant air compressor').should('be.visible')
    cy.get('.workspace-search-input').type('{enter}')
    cy.contains('.asset-title', 'Plant air compressor').should('be.visible')
    cy.get('.workspace-search-dialog').should('not.exist')
  })

  it('uses the same overdue risks on the dashboard, register, and export', () => {
    openReviewerWorkspace()
    cy.request('/api/risk-register/summary').then(({ body }) => {
      const total = body.overdue
      expect(total).to.be.a('number')
      cy.visit('/app')
      if (total > 0) {
        cy.get('.queue-list li').should('have.length', Math.min(total, 3))
      } else {
        cy.contains('.dashboard-queue', 'No overdue').should('be.visible')
      }
      cy.contains('.dashboard-queue a', 'View overdue risks').click()
      cy.location('search').should('include', 'status=overdue')
      cy.contains('.risk-summary-tile', 'Overdue').should('have.attr', 'aria-pressed', 'true')
      cy.get('.risk-count').should('contain.text', String(total))
      cy.request('/api/risk-register?status=overdue&limit=3').then(({ body, headers }) => {
        expect(Number(headers['x-total-count'])).to.eq(total)
        expect(body).to.have.length(Math.min(total, 3))
        body.forEach(risk => {
          expect(risk.status).not.to.eq('closed')
          expect(risk.due_date).to.match(/^\d{4}-\d{2}-\d{2}$/)
        })
      })
      cy.request('/api/risk-register/export.csv?status=overdue').its('headers.content-type').should('include', 'text/csv')
    })
  })

  it('filters the inventory and vulnerability list from visible controls', () => {
    openReviewerWorkspace()
    cy.get('.rail-link[href="/assets"]').click()
    cy.get('#global_search').type('Boiler feed pump', { delay: 0 })
    cy.contains('.asset-link', 'Boiler feed pump').should('be.visible')
    cy.location('search').should('include', 'global_search=Boiler')
    cy.contains('.inventory-search button', 'Clear').click()
    cy.get('#global_search').should('have.value', '')

    cy.intercept('GET', '**/api/vulnerabilities?*').as('vulnerabilities')
    cy.get('.rail-link[href="/vulnerabilities"]').click()
    cy.wait('@vulnerabilities')
    cy.get('.stat-critical').click().should('have.attr', 'aria-pressed', 'true')
    cy.wait('@vulnerabilities').its('request.query.severity').should('eq', 'critical')
    cy.get('.stat-total').click().should('have.attr', 'aria-pressed', 'true')
    cy.wait('@vulnerabilities').its('request.query').should('not.have.property', 'severity')
  })

  it('keeps a populated vulnerability detail readable at phone width', () => {
    cy.viewport(320, 740)
    openReviewerWorkspace()
    cy.intercept('GET', '**/api/vulnerabilities/layout-fixture', {
      id: 'layout-fixture',
      title: 'Maintenance advisory for the production line controller',
      severity: 'medium',
      source: 'custom',
      description: 'Review the maintenance advisory with the equipment owner.'
    })
    cy.intercept('GET', '**/api/vulnerabilities/layout-fixture/assets', [])
    cy.visit('/vulnerabilities/layout-fixture')
    cy.contains('h1', 'Maintenance advisory for the production line controller').should('be.visible')
    cy.contains('.description-text', 'equipment owner').should('be.visible')
    cy.window().should(window => {
      expect(window.document.documentElement.scrollWidth).to.be.at.most(window.innerWidth)
    })
  })

  it('applies appearance across sign-in, profile, and risk details', () => {
    openReviewerWorkspace()
    cy.get('.rail-link[href="/profile"]').click()
    cy.get('.profile-page').should('be.visible')
    cy.get('[data-appearance="dark"]').click().should('have.attr', 'aria-pressed', 'true')
    cy.get('html').should('have.attr', 'data-theme', 'dark')
    cy.get('.profile-page .p-card').first().should('have.css', 'background-color', 'rgb(34, 38, 44)')
    cy.get('.workspace-footer a').should('have.length', 1).and('contain.text', 'License')
    cy.reload()
    cy.get('[data-appearance="dark"]').should('have.attr', 'aria-pressed', 'true')
    cy.get('.rail-link[href="/risk-register"]').click()
    cy.get('.risk-title-link').first().click()
    cy.get('.risk-detail-dialog').should('have.css', 'background-color', 'rgb(34, 38, 44)')
    cy.get('.risk-detail-dialog .p-dialog-header-close').click()
    cy.get('.rail-link[href="/logout"]').click()
    cy.get('.sign-in-card').should('have.css', 'background-color', 'rgb(34, 38, 44)')
    cy.get('[data-appearance="light"]').click().should('have.attr', 'aria-pressed', 'true')
    cy.get('.sign-in-card').should('have.css', 'background-color', 'rgb(255, 255, 255)')
  })
})

describe('Responsive administration screens', () => {
  it('keeps toolbars inside a 320px viewport and gives the create form room', () => {
    cy.viewport(320, 740)
    cy.visit('/login', {
      onBeforeLoad(window) {
        window.localStorage.setItem('user-lang', 'en')
      }
    })
    cy.get('#email').type('admin@example.com')
    cy.get('#password_input').type(Cypress.env('ADMIN_PASSWORD') || 'Admin@123456!', { log: false })
    cy.get('.login-button').click()
    cy.get('.workspace-rail').should('exist')

    const routes = ['/sites', '/areas', '/suppliers', '/manufacturers', '/users', '/locations', '/contacts', '/discovered-devices']
    for (const route of routes) {
      cy.visit(route)
      cy.get('main h1').should('be.visible')
      cy.get('.base-data-table').should('be.visible')
      cy.window().should(window => {
        const document = window.document
        expect(document.documentElement.scrollWidth, route).to.be.at.most(window.innerWidth)
      })
    }

    cy.visit('/sites')
    cy.get('input[aria-label="Search"]').should('be.visible')
    cy.get('button[aria-label="Choose columns"]').should('be.visible')
    cy.contains('.page-header button', 'Create site').click()
    cy.get('[role="dialog"]').should(dialog => {
      const bounds = dialog[0].getBoundingClientRect()
      expect(bounds.width).to.be.greaterThan(270)
      expect(bounds.left).to.be.at.least(0)
      expect(bounds.right).to.be.at.most(320)
    })
    cy.get('[role="dialog"] .p-dialog-header-close').click()
    cy.get('[role="dialog"]').should('not.exist')
  })
})

describe('Authentication screen layout', () => {
  it('keeps the two verification methods readable and labelled on a narrow screen', () => {
    cy.viewport(320, 740)
    cy.visit('/mfa/verify', {
      onBeforeLoad(window) {
        window.localStorage.setItem('user-lang', 'en')
        window.sessionStorage.setItem('mfa_token', 'layout-fixture')
      }
    })
    cy.get('.mfa-verify-page h1').should('be.visible')
    cy.get('label[for="mfa-verification-code"]').should('be.visible')
    cy.get('#mfa-verification-code').should('be.visible')
    cy.contains('button', /use.*recovery code/i).click()
    cy.get('label[for="mfa-backup-code"]').should('be.visible')
    cy.get('#mfa-backup-code').should('be.visible')
    cy.window().should(window => {
      expect(window.document.documentElement.scrollWidth).to.be.at.most(window.innerWidth)
    })
  })

  it('keeps authenticator setup readable when a QR code is present', () => {
    cy.viewport(320, 740)
    cy.intercept('POST', '**/api/users/me/mfa/setup', {
      secret: 'LAYOUTFIXTURE',
      provisioning_uri: 'otpauth://totp/Industrace:layout-fixture?secret=LAYOUTFIXTURE&issuer=Industrace'
    })
    cy.visit('/mfa/setup', {
      onBeforeLoad(window) {
        window.localStorage.setItem('user-lang', 'en')
        window.sessionStorage.setItem('mfa_setup_token', 'layout-fixture')
      }
    })
    cy.get('.mfa-enroll-page h1').should('be.visible')
    cy.get('img[alt="MFA QR code"]').should('be.visible')
    cy.get('.mfa-setup-wizard input[autocomplete="one-time-code"]').should('be.visible')
    cy.window().should(window => {
      expect(window.document.documentElement.scrollWidth).to.be.at.most(window.innerWidth)
    })
  })

  it('shows a readable dark-mode SSO error with a return link', () => {
    cy.viewport(320, 740)
    cy.visit('/auth/sso/error?error=Login%20failed%20at%20100%25', {
      onBeforeLoad(window) {
        window.localStorage.setItem('user-lang', 'en')
        window.localStorage.setItem('industrace.appearance', 'dark')
      }
    })
    cy.contains('h1', 'SSO login error').should('be.visible')
    cy.get('.sso-error-card').should('have.css', 'background-color', 'rgb(34, 38, 44)')
    cy.contains('.sso-error-card p', 'Login failed at 100%').should('be.visible')
    cy.contains('a', 'Back to login').click()
    cy.location('pathname').should('eq', '/login')
  })
})
