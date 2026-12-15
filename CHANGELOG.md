## 4.76.0 (2026-12-15)

### Feat

- **api**: quote every cell of the members CSV
- **api**: offer the members list as a CSV download
- **admin**: show who asked before a verification is approved by hand
- **cilogon**: say what is being approved in verification emails and pages
- **cilogon**: only let the browser that asked confirm an activation link

### Fix

- **admin**: do not present a matching address as a reason to approve
- **cilogon**: stop a login's name carrying a message into security emails
- **cilogon**: send login-link emails to the address the account holds
- **cilogon**: make each emailed link do only what it was issued for

## 4.75.1 (2026-12-10)

### Fix

- **cilogon**: stop activation failing when the login is already linked

## 4.75.0 (2026-12-09)

### Feat

- **cilogon**: record each session's user so logout needs no table scan

### Fix

- **cilogon**: stop logout loading the whole session table into memory

## 4.74.1 (2026-12-09)

### Fix

- **idms**: stop uvicorn probing Django for lifespan support

## 4.74.0 (2026-12-09)

### Feat

- **sentry**: keep personal data out of what is sent to Sentry
- **sentry**: tag events with the release that produced them

## 4.73.1 (2026-12-09)

### Fix

- **cilogon**: give the verification flow a database default

## 4.73.0 (2026-12-04)

### Feat

- **admin**: verify pending users by hand from the admin
- **cilogon**: record the kind of each pending verification

## 4.72.0 (2026-11-24)

### Feat

- **api**: scope the members list to the requesting network
- **api**: make the members list publicly readable

## 4.71.1 (2026-11-09)

### Refactor

- **deploy**: remove the website monitor service

## 4.71.0 (2026-11-03)

### Feat

- **kcb**: add ci-trigger command to start GitHub Actions runs

## 4.70.0 (2026-11-03)

### Feat

- **python**: upgrade python version

## 4.69.0 (2026-11-03)

### Feat

- **traefik**: upgrade traefik version for security patches

## 4.68.0 (2026-11-03)

### Feat

- **health**: report MLA sync credentials and rename key
- **health**: show UP sync credential status to superusers

## 4.67.2 (2026-10-28)

### Fix

- **mla**: accept v3 API response shapes in sync models

## 4.67.1 (2026-10-28)

### Fix

- **deps**: bump filelock to 4.2.4 for published security advisories

## 4.67.0 (2026-10-28)

### Feat

- **stats**: show the country groups document in a modal on the dashboard

### Fix

- **stats**: recognise ROR's XK code for Kosovo in country groups

## 4.66.0 (2026-10-27)

### Feat

- **stats**: show the group member total as a headline at the top of the card
- **stats**: show cumulative member totals per country group
- **stats**: add members-by-region section to the stats dashboard
- **stats**: add country_group_stats management command

## 4.65.2 (2026-10-27)

### Fix

- **csl-styles**: fix duplicated date in MHRA journal styles

## 4.65.1 (2026-10-27)

### Fix

- **docker**: bump Traefik, Redis and Postgres images to patched releases
- **deps**: bump Authlib to 1.9.1 to patch security advisories

## 4.65.0 (2026-10-27)

### Feat

- **up_salesforce**: report missing External Client App credentials to Sentry

## 4.64.0 (2026-10-27)

### Feat

- **sync**: switch the production UP sync to the External Client App class

### Fix

- **up_salesforce**: read UP_ECA_* settings at use time, not at construction

## 4.63.0 (2026-10-27)

### Feat

- **up_salesforce**: add read-only dry-run sync command

## 4.62.0 (2026-10-26)

### Feat

- **up_salesforce**: add up_eca_* management commands to exercise the new credentials
- **up_salesforce**: add UP Salesforce sync via External Client App credentials

## 4.61.0 (2026-10-26)

### Feat

- **stats**: show the number of countries members are based in

### Fix

- **trigger**: trigger the CI process

## 4.60.2 (2026-10-26)

### Fix

- **ror**: import the schema v2 ROR data dump

## 4.60.1 (2026-10-26)

### Fix

- **ror**: make match_ror rebuild ROR lookups for every institution

## 4.60.0 (2026-10-26)

### Feat

- **stats**: include ROR country in the users CSV and table

### Fix

- **stats**: replace the stats row atomically and guard the dashboard
- **stats**: comply with the OpenStreetMap tile policy and add a map fallback

### Perf

- **stats**: stream users in chunks when building stats

## 4.59.1 (2026-10-26)

### Refactor

- **loadtest**: remove the Prometheus and Grafana metrics stack

## 4.59.0 (2026-10-26)

### Feat

- **health**: report Python version and ECS service name

## 4.58.0 (2026-10-26)

### Feat

- **tooling**: add up, down and logs commands for the local HTTPS stack
- **tooling**: add local build, push and deploy tool for use when CI is down

### Fix

- **tests**: drop event-loop-bound Future from works_html test setup
- **build**: trigger build
- **members**: clip over-long interest tags to the card

## 4.57.0 (2026-10-22)

### Feat

- **members**: make each member card a single clickable link

## 4.56.0 (2026-10-22)

### Feat

- **members**: add a per-page selector that keeps the grid complete

## 4.55.0 (2026-10-22)

### Feat

- **members**: show the directory as a grid of compact cards
- **members**: order the directory by login recency

## 4.54.2 (2026-10-21)

### Fix

- **deps**: remove unmaintained django-bleach and upgrade bleach to 6.4.0

## 4.54.1 (2026-10-13)

### Fix

- **HASTAC**: remove hastac from open networks

## 4.54.0 (2026-10-12)

### Feat

- **dependencies**: bump loadtest subproject pins
- **dependencies**: upgrade django to 6.1.2 and align pins
- **dependencies**: upgrades

### Fix

- **newprofile**: never allow migrations on the wordpress database
- **cilogon**: declare ALLOWED_HOSTS in network subdomain login tests
- **lint**: restore djlint django profile

## 4.53.0 (2026-10-05)

### Feat

- **ui**: add site-wide incident recovery banner

## 4.52.0 (2026-09-02)

### Feat

- **badges**: let users drag and drop to reorder their profile badges

## 4.51.0 (2026-09-01)

### Feat

- **ui**: link header logo and wordmark to hcommons.org

## 4.50.0 (2026-08-11)

### Feat

- **profiles**: staff-managed badges on profile pages

### Fix

- **badges**: drop duplicate heading on mass award admin page

## 4.49.3 (2026-07-31)

### Fix

- **members**: apply search filter on network-scoped member listings

## 4.49.2 (2026-07-29)

### Fix

- **search**: set default url to use http as now on internal network

## 4.49.1 (2026-07-24)

### Fix

- **urls**: add handling of /members/me/

## 4.49.0 (2026-07-24)

### Feat

- **cilogon**: make broker-client hub configurable; enable dev testing
- **cilogon**: propagate logout to broker-client satellite hosts
- **cilogon**: reflect cross-domain logins on satellite hosts
- **cilogon**: broker-client login for satellite profile hosts
- **cookies**: host-aware session/CSRF cookie domain
- **stemedplus**: point StemEd+ links at stemedplus.org
- **members**: scope directory on dedicated per-network profile hosts

### Fix

- **docker**: install build-essential in the base run stage
- **cilogon**: read broker-client final_redirect from the token payload

## 4.48.0 (2026-07-21)

### Feat

- **cilogon**: show display names in settings network memberships list

## 4.47.0 (2026-07-21)

### Feat

- **cilogon**: add per-network taglines to open registration

## 4.46.0 (2026-07-13)

### Feat

- **idms**: add read-only maintenance mode for the identity broker

### Fix

- **works**: handle Invenio 13 dict-shaped thumbnails links

## 4.45.0 (2026-07-09)

### Feat

- **idms**: add read-only maintenance mode for the identity broker

### Fix

- **works**: handle Invenio 13 dict-shaped thumbnails links

## 4.44.0 (2026-07-07)

### Feat

- **cilogon**: show reserved-username rejection inline on signup form
- **cilogon**: add copy-paste import/export for reserved usernames
- **cilogon**: add configurable reserved-username validation to signup

### Fix

- **migrations**: merge central_user_id leaf nodes after dev merge
- **profile**: make central_user_id optional in forms
- **migrations**: add state-only migration for WpTerm model
- **api**: make GroupDetailSerializer URL network-aware
- **profile**: make profile sidebar group links network-aware

## 4.43.2 (2026-06-26)

### Fix

- **profile**: make central_user_id optional in forms

## 4.43.1 (2026-06-15)

### Fix

- **broker**: add msu test domain to defaults
- **cilogon**: forward network-subdomain login through the registered domain

## 4.43.0 (2026-06-15)

### Feat

- **members**: show the record count for the displayed member subset
- **networks**: per-network domain overrides for nav links
- **networks**: make navbar community links network-aware
- **networks**: enforce the network allowlist on path-based routes
- **networks**: reject unknown network subdomains
- **networks**: display human network names on member listings
- **networks**: trust, route and share sessions across network subdomains
- **networks**: detect network subdomains and scope the members directory
- **urls**: serve all /members/ routes under a network prefix
- **members**: support remote resume state for backfill_memberships
- **members**: add resumable --state-file to backfill_memberships
- **members**: add backfill_memberships management command
- **members**: add /network/<network>/members/ listing
- **works**: add go_to_works redirect route to NAV_WORKS_URL
- **urls**: add public profile route members/<user>/profile/public/
- **health**: report deploy branch, image tag and commit SHA

### Fix

- **networks**: bare profile domain never shows network nav domains
- **profile**: strip the @ from Bluesky profile links
- **networks**: derive the Works nav default from the environment domain
- **members**: make backfill remote state visible and stop-safe
- **roles**: apply role_overrides when profile has no synced membership data
- **works**: make /works/ route reachable and fix view signature

### Refactor

- **networks**: remove the referer-based sticky nav mechanism

## 4.42.1 (2026-06-12)

### Fix

- **roles**: apply role_overrides when profile has no synced membership data

## 4.42.0 (2026-06-12)

### Feat

- **members**: support remote resume state for backfill_memberships
- **members**: add resumable --state-file to backfill_memberships
- **members**: add backfill_memberships management command

### Fix

- **members**: make backfill remote state visible and stop-safe

## 4.41.1 (2026-06-12)

### Fix

- **profile**: strip the @ from Bluesky profile links

## 4.41.0 (2026-06-04)

### Feat

- **idms**: add local IDMS settings for local boot/testing
- **idms**: add ASGI entrypoint, IDMS settings and broker deps
- **cilogon**: add async broker views and IDMS URLconf
- **cilogon**: add CILOGON_PROMPT_LOGIN to force IdP re-auth

### Fix

- **ci**: push the IDMS dev image with its own build tag
- **webhook**: stop leaking auth token in query string and logs
- **webhook**: send Bearer auth header and log non-2xx responses
- **cilogon**: derive JWKS endpoint and iss claim from configured host

### Refactor

- **idms**: share broker overrides and add dev settings

## 4.40.0 (2026-05-29)

### Feat

- **urls**: auto-open avatar/cover modal on legacy BuddyPress URLs

### Fix

- **newprofile**: handle JSONDecodeError in works_deposits_edit

## 4.39.0 (2026-05-28)

### Feat

- **urls**: route legacy BuddyPress profile URLs to edit page

## 4.38.0 (2026-05-28)

### Feat

- **admin**: show profile name and username in admin choices
- **ui**: use Knowledge Commons logo image and refine header branding
- **broker**: allow msu.edu in WordPress and Works broker domains

### Fix

- **admin**: use fully-qualified path for CustomAdminSite default_site
- **works**: handle academic year ranges in publication dates
- **cilogon**: soften silent_login failure modes
- **cilogon**: delete Redis session copies on logout, not just DB rows
- **sync**: correct COmanage role mapping for multi-society members

### Refactor

- **cilogon**: drop silent_login Referer gate

## 4.37.0 (2026-05-27)

### Feat

- **cilogon**: include localhost in BROKER_ALLOWED_REFERER_DOMAINS default
- **cilogon**: gate browser-facing broker silent-login by Referer

## 4.36.1 (2026-05-27)

### Perf

- **gunicorn**: increase workers to 5 and tighten timeouts to 15s

## 4.36.0 (2026-05-22)

### Feat

- **profiles**: make Profile.username case-insensitive via citext
- **profiles**: add command to resolve case-insensitive username collisions

## 4.35.0 (2026-05-22)

### Feat

- **ui**: use Knowledge Commons logo image and refine header branding

## 4.34.2 (2026-05-22)

### Fix

- **cilogon**: delete Redis session copies on logout, not just DB rows

## 4.34.1 (2026-05-22)

### Perf

- **cilogon**: preload OIDC discovery metadata at worker startup
- **common**: skip RefererNavMiddleware session write on broker URLs
- **cilogon**: instrument broker views with Server-Timing + DEBUG profiler

## 4.34.0 (2026-05-21)

### Feat

- **remediation**: add fix_role_override_leak management command

## 4.33.1 (2026-05-21)

### Fix

- **sync**: stop role_overrides leaking into is_member_of

## 4.33.0 (2026-05-21)

### Feat

- **sync**: honour role_overrides in is_member_of and expose notify_subscribers

### Fix

- **cilogon**: collapse legacy duplicate token-association rows on first hit
- **cilogon**: de-duplicate TokenUserAgentAssociations via natural-key update_or_create

### Refactor

- **enrol**: use role_overrides for HASTAC/STEMED+ bulk enrolment

### Perf

- **cilogon**: cut /broker/silent-login/ latency to a cookie-and-cache check
- **settings**: route Django sessions through Redis via cached_db backend

## 4.32.0 (2026-05-21)

### Feat

- **cilogon**: normalise stored emails to lowercase for case-insensitive matching

## 4.31.0 (2026-05-21)

### Feat

- **enrol_hastac**: bulk-enrol users on HASTAC from an email file

## 4.30.0 (2026-05-21)

### Feat

- **enrol_stemedplus**: bulk-enrol users on STEMEd+ from an email file

## 4.29.0 (2026-05-20)

### Feat

- **import_comanage**: refresh local membership JSON after import

## 4.28.1 (2026-05-20)

### Perf

- **docker**: own /opt/venv at copy time in base image

## 4.28.0 (2026-05-20)

### Feat

- **broker**: allow msu.edu in WordPress and Works broker domains

## 4.27.4 (2026-05-20)

### Fix

- **sync**: correct COmanage role mapping for multi-society members

## 4.27.3 (2026-05-20)

### Fix

- **members**: skip empty affiliation links on members list

## 4.27.2 (2026-05-14)

### Perf

- **newprofile**: trim mysql_data view to what the partial actually uses

## 4.27.1 (2026-05-14)

### Fix

- **loadtest**: declare WORDPRESS_DOMAIN/WORKS_DOMAIN in loadtest settings

### Perf

- **newprofile**: cache works_deposits HTMX fragment and skip chart when works hidden

## 4.27.0 (2026-05-14)

### Feat

- **loadtest**: add profile-page locustfile with per-HTMX-fragment hops

## 4.26.7 (2026-05-14)

### Fix

- **cilogon**: collapse N delete_associations calls into one, drop dead hard_refresh write
- **cilogon**: bound revoke_token HTTP calls with a 5s timeout

### Perf

- **cilogon**: replace django_session full scan with Redis user→sessions index
- **cilogon**: fan out token revocation in app_logout via ThreadPoolExecutor
- **cilogon**: add compound index on TokenUserAgentAssociations(user_agent, user_name, app)

## 4.26.6 (2026-05-14)

### Perf

- **django**: tune gunicorn for I/O-bound concurrency on shared-CPU container

## 4.26.5 (2026-05-14)

### Perf

- **loadtest**: switch Locust users to FastHttpUser for higher per-VU throughput

## 4.26.4 (2026-05-11)

### Fix

- **loadtest**: hardcode ALLOWED_HOSTS=['*'] to match production

## 4.26.3 (2026-05-11)

### Fix

- **loadtest**: gate optional dev apps on import availability

## 4.26.2 (2026-05-09)

### Fix

- **works**: make tenacity retry effective and memoise per-instance failure

## 4.26.1 (2026-05-08)

### Fix

- **logging**: drop mail_admins, rely on Sentry for request errors

## 4.26.0 (2026-05-08)

### Feat

- **loadtest**: wire up Prometheus /metrics and add observability runbook

## 4.25.0 (2026-05-07)

### Feat

- **loadtest**: add stress test suite for the IDMS
- **docker**: add host.docker.internal extra_hosts to compose files
- **settings**: allow CILOGON_DISCOVERY_URL to be overridden via env

## 4.24.3 (2026-05-07)

### Fix

- **cilogon**: add logging for misconfigured LOGOUT_ENDPOINTS
- **cilogon**: restrict /logout/ to authenticated POST

## 4.24.2 (2026-05-07)

### Fix

- **cilogon**: add debug logging on logout flush

## 4.24.1 (2026-05-06)

### Fix

- **newprofile**: edit-profile social row layout and label wrapping

## 4.24.0 (2026-05-06)

### Feat

- **newprofile**: restore Facebook, LinkedIn, and Website on profile
- **newprofile**: URL coercion helper for legacy social-link values

## 4.23.1 (2026-05-06)

### Fix

- **newprofile**: persist new academic interests instead of posting raw text

## 4.23.0 (2026-05-06)

### Feat

- **newprofile**: allow bulleted and numbered lists in profile fields

## 4.22.6 (2026-05-06)

### Fix

- **newprofile**: align rich-text editor and sanitiser allowlist

## 4.22.5 (2026-05-06)

### Perf

- **rest_api**: bulk-resolve group inviters to kill /api/v1/subs/ n+1

## 4.22.4 (2026-05-01)

### Fix

- **cilogon**: defend email verification against link-scanner pre-fetch

## 4.22.3 (2026-05-01)

### Fix

- **rest-api**: remove "results" key from ProfileDetailView to tally with swagger api docs

## 4.22.2 (2026-04-29)

### Fix

- **comanage**: handle 204 No Content responses without aborting import

## 4.22.1 (2026-04-29)

### Fix

- **csrf**: allow test domain
- **sql_import**: handle sqloxide 0.61 AST shape changes

## 4.22.0 (2026-04-28)

### Feat

- **settings**: load broker allowed_domains from env vars

### Fix

- **deps**: resolve uv.lock merge conflict from main
- **profiles**: revert blanket html.unescape, add sanitize_profile command
- **profiles**: unescape HTML entities before sanitizing profile content

## 4.21.1 (2026-04-24)

### Fix

- **arlisna**: parse dict entries for Awards and Committees

## 4.21.0 (2026-04-24)

### Feat

- **profiles**: allow users to delete their CV from the edit-profile page

## 4.20.0 (2026-04-24)

### Feat

- **cc_search**: add test_search_update command and CC_SEARCH_API_KEY setting

### Fix

- **mastodon**: guard against None username/server in feed fetch
- **profiles**: bail gracefully when WordPress cover meta is malformed

## 4.19.0 (2026-04-21)

### Feat

- **mailchimp**: add update_email management command with dry-run

### Fix

- **profiles**: revert blanket html.unescape, add sanitize_profile command
- **profiles**: unescape HTML entities before sanitizing profile content
- **profiles**: sanitize HTML in profile display and import pipeline
- **mailchimp**: update subscriber email in Mailchimp before WordPress sync

## 4.18.1 (2026-04-21)

### Fix

- **rest_api**: prepend https:// to scheme-less APIClientConfig base_url

## 4.18.0 (2026-04-02)

### Feat

- **mailchimp**: support --email flag in mailchimp_manage add/unsubscribe
- **mailchimp**: add mailchimp_manage command for add, update-email, unsubscribe
- **mailchimp**: add update_email management command with dry-run

### Fix

- **mailchimp**: use subscriber hash in remove function
- **mailchimp**: use subscriber hash for Mailchimp member lookups
- **mailchimp**: update subscriber email in Mailchimp before WordPress sync

## 4.17.7 (2026-04-02)

### Fix

- **tests**: resolve flaky padding oracle resistance test

## 4.17.6 (2026-04-02)

### Fix

- **groups**: unslash WordPress-escaped group names in template view

## 4.17.5 (2026-04-02)

### Fix

- **logging**: suppress admin error emails from health check endpoint

## 4.17.4 (2026-04-02)

### Fix

- **api**: scope cover image query to current user

## 4.17.3 (2026-04-02)

### Fix

- **views**: handle webhook failures gracefully in edit-profile

## 4.17.2 (2026-04-02)

### Fix

- **mastodon**: downgrade HTTP errors to warning level logging

## 4.17.1 (2026-04-02)

### Fix

- **settings**: read WORKS_UPDATE_ENDPOINTS from environment variable

## 4.17.0 (2026-04-01)

### Feat

- **nav**: rewrite navigation links based on referrer network address

## 4.16.1 (2026-04-01)

### Fix

- **ci**: switch AWS auth from static keys to OIDC federation

## 4.16.0 (2026-03-31)

### Feat

- **cli**: add audit_duplicate_profiles management command

### Fix

- **docker**: grant django user ownership of /opt/venv
- **models**: enforce unique username constraint on Profile model

## 4.15.0 (2026-03-31)

### Feat

- **dev**: add NO_CACHE option to Makefile build targets
- **dev**: add Makefile for local development without ECR access

### Fix

- **ci**: revert deploy job name to plain "Deploy"
- **tests**: move orphaned cilogon tests into class and convert to behavioral assertions
- **onboarding**: improve Welcome and Registration page wording and layout

### Refactor

- **tests**: remove implementation-detail assertions from remaining test files
- **tests**: remove logger mock assertions from utils tests
- **tests**: remove mock-call assertions from API tests
- **tests**: remove implementation-detail assertions from mastodon tests
- **tests**: convert view tests from mock-call to response assertions

## 4.14.2 (2026-03-31)

### Fix

- **ci**: show target environment in deploy job name
- **tests**: update profile photo tests for prefetch-friendly .all()
- **members**: wrap prefetched queryset in list() to use cache
- **tests**: update utils tests for improved error handling
- **api**: improve error handling in logout and health probe
- **health**: log exceptions so Sentry captures component failures
- **broker**: normalize quote style for msucommons-dev.org in allowed domains

### Perf

- **members**: fix N+1 query on profileimage_set in /members/

## 4.14.1 (2026-03-30)

### Fix

- **deploy**: restore monitor container in production compose

## 4.14.0 (2026-03-30)

### Feat

- **ci**: add ECR-cached base images for faster Docker builds

### Fix

- **docker**: add BUILD_ENV to simplified Dockerfiles
- **profile**: add wordpress_domain to context for htmx loading of mysql data

### Refactor

- **ci**: unify CI and deploy workflows into single pipeline

## 4.13.1 (2026-03-30)

### Fix

- **deploy**: remove monitor container from production compose

## 4.13.0 (2026-03-30)

### Feat

- **ci**: add base image Dockerfile and manual build workflow

## 4.12.0 (2026-03-30)

### Feat

- **cv**: auto-upload CV on file selection via AJAX
- **cv**: add AJAX CV upload endpoint

### Fix

- resolve uv.lock merge conflict
- **cv**: move inline styles to profile.css for linter compliance

## 4.11.0 (2026-03-30)

### Feat

- **monitor**: add S3-based state persistence and auto-deactivation
- **profile**: add debug logging to avatar WordPress sync
- **profile**: call sync_avatar_to_wordpress after avatar upload
- **settings**: add WORDPRESS_AVATAR_UPDATE_URL setting

## 4.10.0 (2026-03-28)

### Feat

- **profile**: strip leading @ from social media handles on save
- **profile**: add @ prefix before social media handle fields

### Fix

- **profile**: prepend @ to Bluesky on save, strip @ from edit initials

## 4.9.0 (2026-03-28)

### Feat

- **works**: add toggle to show/hide Works chart (PR)
- **works**: add toggle to show/hide Works chart
- **works**: add toggle to show/hide Works chart
- **works**: gate chart display on show_works_chart toggle
- **works**: add show_works_chart to ProfileForm with checkbox widget
- **works**: add show_works_chart field to Profile model

### Fix

- **works**: improve chart toggle checkbox layout
- **works**: handle WordPress DB unavailability when saving profile
- **profile**: prevent dragged URLs from social media edit fields
- **profile**: prevent dragged URLs from social media edit fields
- **profile**: replace anchor tags with spans for social media edit fields
- **works**: move chart toggle below heading row to prevent overlap

## 4.8.0 (2026-03-27)

### Feat

- **memberships**: add show_memberships to profile_info HTMX view context
- **memberships**: add display, edit, and HTMX partial templates
- **memberships**: add show_memberships to ProfileForm with checkbox widget
- **memberships**: add memberships to PROFILE_FIELDS_LEFT after projects
- **memberships**: add show_memberships field to Profile model

### Fix

- **badges**: remove unused badge generation code
- **a11y**: use nav landmark for sidebar navigation
- **a11y**: show hamburger menu on mobile, replace KC logo
- **a11y**: replace invalid div separator with CSS pseudo-element in nav
- **badges**: use case-insensitive comparison for STEMED+ and fix formatting
- **badges**: hide stemedplus on non-member
- **badges**: add HASTAC and STEMEd+ badges and fix org membership logic
- **templates**: correct Bluesky alt text typo
- **a11y**: add proper aria links and hidden indicators to social media status buttons
- **a11y**: add labels to social links and photo upload modals
- **deps**: resolve pyOpenSSL/cryptography incompatibility
- **a11y**: add title attribute to search submit button
- **tests**: mock external HTTP calls in logout and utils tests
- **ci**: mount postgres volume at /var/lib/postgresql for postgres 18
- **ci**: add initdb locale args for postgres 18 and log on failure
- **ci**: escape POSTGRES_USER in healthcheck and fix corrupted yaml
- **a11y**: add labels to search button and mobile nav toggle
- **a11y**: replace invalid div separator with CSS pseudo-element in nav
- **a11y**: improve focus indicators and add members search label
- **a11y**: add skip-to-content link and aria-hidden on nav icons
- **a11y**: add label to notification bell icon
- **badges**: use case-insensitive comparison for STEMED+ and fix formatting
- **badges**: hide stemedplus on non-member
- **badges**: add HASTAC and STEMEd+ badges and fix org membership logic
- **templates**: correct Bluesky alt text typo

### Refactor

- **ci**: move postgres compose config from production to github

## 4.7.0 (2026-03-24)

### Feat

- **docker**: use uv sync in entrypoints and uv run in start scripts
- **docker**: include uv binary and env config in run stage
- **ci**: update RTD and Dependabot configs for uv
- **docker**: replace pip with uv in all Dockerfiles
- **deps**: add uv dependency groups to pyproject.toml

### Fix

- **docker**: disable uv cache for production and dev containers
- **docker**: use PATH-resolved gunicorn instead of hardcoded path
- **docker**: use /opt/venv for uv virtual environment path
- **docker**: add .venv to .dockerignore

### Refactor

- **deps**: remove pip requirements files

## 4.6.0 (2026-03-23)

### Feat

- **health**: add API endpoint connectivity checks to health view

## 4.5.2 (2026-03-20)

### Fix

- **profiles**: set TinyMCE forced_root_block to paragraph element
- **profiles**: remove linebreaksbr filter from TinyMCE HTML output

## 4.5.1 (2026-03-20)

### Fix

- **tests**: add email and emails attrs to mock profile in broker tests

## 4.5.0 (2026-03-20)

### Feat

- **broker**: include primary_email and other_emails in broker token payload

## 4.4.0 (2026-03-19)

### Feat

- **broker**: pass final_redirect in silent login no_session redirect

## 4.3.1 (2026-03-18)

### Fix

- **tests**: close DB connections in concurrent test threads

## 4.3.0 (2026-03-18)

### Feat

- **broker**: add final_redirect parameter to broker flow

## 4.2.0 (2026-03-18)

### Feat

- **broker**: add /broker/silent-login/ endpoint for transparent SSO

## 4.1.1 (2026-03-18)

### Fix

- **broker**: add csrf_exempt to verify_broker_nonce endpoint
- **broker**: add csrf_exempt to verify_broker_nonce endpoint

## 4.1.0 (2026-03-18)

### Feat

- **members**: add academic interest filtering to members list

## 4.0.0 (2026-03-18)

### BREAKING CHANGE

- Profiles now acts as an identity broker for third-party
apps (WordPress, Works). Instead of forwarding CILogon authorization
codes for third-party apps to exchange independently, Profiles exchanges
the code itself and passes encrypted userinfo via a broker_token
parameter. Third-party apps must implement the new broker callback flow
and can remove their direct CILogon client credentials.

### Feat

- **auth**: add identity broker for third-party app authentication
- **templates**: add Register link to header for unauthenticated users
- **docker**: add SSL support and PyCharm debug compatibility for local dev
- **docker**: add nano and rsync to all Dockerfile variants, closes #355
- **groups-api**: add slug to serializer to match previous api structure
- **cilogon**: add catch-all route for BuddyPress settings URLs

### Fix

- **settings**: remove sah from defaults of open registration networks
- **groups-api**: strip WordPress backslash escaping from group API output

## 3.23.1 (2026-03-04)

### Fix

- **rest_api**: correct groupblog meta_key and enhance GroupDetailSerializer

## 3.23.0 (2026-03-03)

### Feat

- **cilogon**: add x-auth header to WordPress email sync request, refs #324

## 3.22.0 (2026-03-02)

### Feat

- **cilogon**: sync primary email changes to WordPress via REST API, refs #324

## 3.21.0 (2026-02-27)

### Feat

- **settings**: make Works domain configurable per environment, closes #334

## 3.20.0 (2026-02-27)

### Feat

- **settings**: make WordPress domain configurable per environment, closes #335

## 3.19.4 (2026-02-18)

### Fix

- **profile**: use correct URL name for user cover upload, closes #326
- **settings**: add TINYMCE_JS_URL override to dev settings, closes #325

## 3.19.3 (2026-02-18)

### Fix

- **storage**: set public-read ACL on media storage backend, closes #323, refs #321

## 3.19.2 (2026-02-18)

### Fix

- **uploads**: return JSON errors from image upload endpoints, refs #322, refs #321

## 3.19.1 (2026-02-12)

### Fix

- **api**: include bluesky handle in profile info response

## 3.19.0 (2026-02-11)

### Feat

- **profile**: allow staff to edit other users' profiles
- **urls**: add alternative profile path for BuddyPress compatibility

### Fix

- **nav**: use request.user for auth check in logout link
- **profile**: hide follower count when WordPress database is unreachable
- **nav**: render logout link directly instead of via htmx swap

## 3.18.0 (2026-02-11)

### Feat

- **nav**: make sidebar links configurable via environment variables

### Fix

- **header**: show user name when WordPress database is unavailable
- **cilogon**: handle InvalidClaimError in OAuth callback

## 3.17.2 (2026-02-10)

### Fix

- **cilogon**: handle InvalidClaimError in OAuth callback

## 3.17.1 (2026-02-10)

### Fix

- **cilogon**: store idp_name in EmailVerification so SubAssociation gets it on activation

## 3.17.0 (2026-02-10)

### Feat

- **monitor**: get website_url from environment
- **monitor**: add new monitoring tool
- **cilogon**: allow dynamic configuration of cilogon proxy environment
- **cilogon**: better error handling and logging
- **cilogon**: check for expiry date on verification tokens in the association routine
- **cilogon**: added encryption at rest to access and refresh tokens
- **profiles**: add cv upload function
- **api**: add superadmin status flag to api and management command to toggle superadmin

### Fix

- **monitor**: add Ian to email list
- **cilogon**: fix to cilogon rest_api sub return
- **monitor**: fixes to logging
- **monitor**: fix default for check_website environment var
- **monitor**: run tests in ci
- **cilogon**: stricter validation on form inputs to improve security
- **cilogon**: move user creation inside atomic transaction to avoid race conditions and orphaned user objects
- **cilogon**: remove logging of sensitive variables
- **up-api**: use contact field in api instead of account and check for kc eligibility
- **logout**: fix logout logic to logout all sessions
- **logout**: fix logout when no user found
- **logout**: add logging to logout api call
- **logout**: fixes to logout ping system
- **settings**: use sparkpost on dev
- **logout**: lower timeout threshold for signal and add option to disable flush signalling
- **logout**: set username correctly in logout function
- **logout**: add logging
- **logout**: ensure logout hooks are called
- **logout**: fix tests and add logout variable from env

## 3.16.5 (2026-02-10)

### Fix

- **logout**: use POST instead of GET for logout endpoint requests

## 3.16.4 (2026-02-06)

### Fix

- **mla-sync**: make authentication password a secretstr to prevent credential leaks on logging in the mla api

## 3.16.3 (2026-02-05)

### Fix

- **security**: add timing normalization to prevent user enumeration
- **settings**: add note about development domains and reinstate these
- **security**: remove dev domains from forwarding whitelist defaults
- **security**: require separate encryption key from API bearer token
- **security**: use constant-time comparison for bearer token validation
- **security**: use UUID-only URLs for email verification

### Refactor

- **views**: refactor for pre-commit checks
- **test-encryption**: refactor test-encryption file to meet pre-commit linting specs
- **emails**: remove unassigned variables

## 3.16.2 (2026-02-05)

### Fix

- **tests**: patch requests.get instead of requests.post in logout tests

## 3.16.1 (2026-02-04)

### Refactor

- **docs**: rename universal logout doc to use snake case

## 3.16.0 (2026-02-04)

### Feat

- **registration**: add optional network membership selection

### Fix

- **registration**: make checkboxes smaller and not reverse indented
- **registration**: fix display of initial registration page

## 3.15.2 (2026-01-27)

### Refactor

- **jetbrains**: remove jetbrains ide files non-destructively

## 3.15.1 (2026-01-27)

### Refactor

- **jetbrains**: remove jetbrains ide files (.idea)
- **devcontainer**: remove extraneous devcontainer folder
- **windsurf**: remove windsurf environment

## 3.15.0 (2026-01-27)

### Feat

- **registration**: require email verification before login

## 3.14.2 (2026-01-26)

### Fix

- **register**: add checks against race condition on registration page

## 3.14.1 (2026-01-23)

### Refactor

- **pages**: refactor to meet linter standards

## 3.14.0 (2026-01-23)

### Feat

- **registration**: add terms and conditions acceptance checkbox

### Fix

- **registration**: changes to default registration item

## 3.13.4 (2026-01-09)

### Fix

- **monitor**: add Ian to email list

## 3.13.3 (2026-01-09)

### Fix

- **cilogon**: fix to cilogon rest_api sub return

## 3.13.2 (2026-01-09)

### Fix

- **monitor**: fixes to logging

## 3.13.1 (2026-01-09)

### Fix

- **monitor**: fix default for check_website environment var

## 3.13.0 (2026-01-09)

### Feat

- **monitor**: get website_url from environment

## 3.12.1 (2026-01-09)

### Fix

- **monitor**: run tests in ci

## 3.12.0 (2026-01-09)

### Feat

- **monitor**: add new monitoring tool

## 3.11.1 (2026-01-07)

### Fix

- **cilogon**: stricter validation on form inputs to improve security
- **cilogon**: move user creation inside atomic transaction to avoid race conditions and orphaned user objects

## 3.11.0 (2026-01-06)

### Feat

- **cilogon**: allow dynamic configuration of cilogon proxy environment
- **cilogon**: better error handling and logging
- **cilogon**: check for expiry date on verification tokens in the association routine

### Fix

- **cilogon**: remove logging of sensitive variables

## 3.10.0 (2026-01-06)

### Feat

- **cilogon**: added encryption at rest to access and refresh tokens

## 3.9.1 (2025-12-19)

### Fix

- **profiles**: add migrations

## 3.9.0 (2025-12-19)

### Feat

- **profiles**: add cv upload function

### Fix

- **logout**: fix tests and add logout variable from env

## 3.8.3 (2025-12-18)

### Fix

- **profiles**: add ability to make superadmin and change cover image to profile image

## 3.8.2 (2025-12-18)

### Fix

- **oauth**: fix handling jsondecodeerror in oauth.decide

## 3.8.1 (2025-12-18)

### Fix

- **oauth**: handle missing state parameter

## 3.8.0 (2025-12-17)

### Feat

- **members**: add user search ability

### Fix

- **up-api**: use contact field in api instead of account and check for kc eligibility
- **logout**: fix logout logic to logout all sessions
- **logout**: fix logout when no user found
- **logout**: add logging to logout api call
- **logout**: fixes to logout ping system
- **settings**: use sparkpost on dev
- **logout**: lower timeout threshold for signal and add option to disable flush signalling
- **logout**: set username correctly in logout function
- **logout**: add logging
- **logout**: ensure logout hooks are called
- **logout**: fix tests and add logout variable from env

## 3.7.1 (2025-12-11)

### Fix

- **logout**: add username to logout

## 3.7.0 (2025-12-09)

### Feat

- **api**: add superadmin status flag to api and management command to toggle superadmin

## 3.6.0 (2025-12-08)

### Feat

- **dump**: new command to dump users and their organizational memberships (takes a very long time to run)

### Fix

- **works**: add guard to input validation for no entries
- **works**: fix pluralization of syllabi
- **works**: add additional pluralizations to avoid "bibliographys"
- **works-deposits**: fix bug with parsing works-deposits and include regression test
- **dev-requirements**: fix merge
- **traefik**: add new dev rules on traefik
- **registration**: fixes to the registration process
- **header-bar**: add logout link even when mysql engine fails
- **association**: ensure that https is used for association
- **dev**: remove merge markers
- **merge**: fix merge
- **merge**: merging main
- **cilogon**: further handling of redirect
- **cilogon**: add handling for dev domain
- **traefik**: add new dev rules on traefik

## 3.5.1 (2025-12-04)

### Fix

- **registration**: fixes to the registration process
- **header-bar**: add logout link even when mysql engine fails
- **association**: ensure that https is used for association
- **traefik**: add new dev rules on traefik

## 3.5.0 (2025-12-04)

### Feat

- **mailchimp**: add mailchimp functionality

### Fix

- **association**: allow association by any attached email
- **arlisna**: add synchronisation error handling

## 3.4.3 (2025-12-03)

### Fix

- **traefik**: add new dev rules on traefik

## 3.4.2 (2025-12-03)

### Fix

- **cilogon**: further handling of redirect
- **traefik**: add new dev rules on traefik

## 3.4.1 (2025-12-03)

### Fix

- **cilogon**: do not infinite redirect if on dev

## 3.4.0 (2025-12-03)

### Feat

- **dump**: new command to dump users and their organizational memberships (takes a very long time to run)

### Fix

- **cilogon**: add handling for dev domain
- **traefik**: add new dev rules on traefik

## 3.3.0 (2025-11-27)

### Feat

- **stats**: add profile link to stats download

## 3.2.0 (2025-11-25)

### Feat

- **images**: load images directly from disk where possible
- **api**: add inviter details to user display api

## 3.1.0 (2025-11-25)

### Feat

- **api**: add avatars to group api routes and rewrite group handling

## 3.0.0 (2025-11-24)

### BREAKING CHANGE

- The API changes here are breaking because fields are renamed (external_sync_groups --> groups and external_sync_memberships --> memberships)

### Feat

- **api**: rename api fields

## 2.52.0 (2025-11-24)

### Feat

- **cover-image**: add ability to upload cover image

## 2.51.3 (2025-11-20)

### Fix

- **avatars**: auto-update avatar when new image is uploaded

## 2.51.2 (2025-11-20)

### Fix

- **avatars**: ensure profile edit does not delete avatar

## 2.51.1 (2025-11-20)

### Refactor

- **utils**: add extensive logging to debug s3 issue

## 2.51.0 (2025-11-20)

### Feat

- **s3**: add s3 write command

## 2.50.1 (2025-11-20)

### Fix

- **avatars**: check for s3 urls in determining local avatar and use utils function to get avatar in search api update

## 2.50.0 (2025-11-19)

### Feat

- **cc**: add cc search api updates when a user updates their profile

### Fix

- **search**: handle missing internal id

## 2.49.2 (2025-11-19)

### Fix

- **profile**: fix passing username to htmx
- **base**: change kc logo to block
- **home**: change login link to use local url

## 2.49.1 (2025-11-19)

### Fix

- **home**: remove wrapping divs to create responsive flow

## 2.49.0 (2025-11-18)

### Feat

- **home**: add incomplete homepage layout and design
- **spam-users**: add command to list all spam users

### Fix

- **search**: add error display
- **search**: add url to search form

## 2.48.0 (2025-11-18)

### Feat

- **search**: add search capacity

## 2.47.0 (2025-11-17)

### Feat

- **search**: initial search work

## 2.46.1 (2025-11-17)

### Fix

- **header-bar**: use correct template for header bar

## 2.46.0 (2025-11-14)

### Feat

- **settings**: add ability to join and leave open networks
- **settings**: allow staff members to edit other accounts and lock regular users to editing just their profile
- **roles**: import sah roles by csv
- **roles**: add details of roles that take effect
- **roles**: add legacy comanage roles display and delete
- **roles**: fix bugs and improve role handling, including stemed+
- **roles**: add further caching to external role sync with optional cache defeat parameters on sync
- **roles**: add role overrides to allow local administrators to specify roles for users
- **webhook**: add webhook simulator for local testing
- **manage_logins**: add garbage collection on email verifications over 48hrs old

### Fix

- **version**: bump version manually
- **profiles**: add gin indexing to arrayfields to optimize contains queries
- **profiles**: fix organizational display logic to iterate over dictionary instead of assumed list
- **profiles**: move edit roles button so as not to be eclipsed by memberships
- **memberships**: change get_external_memberships to return result of deferred call
- **profiles**: change text to add email management to button

## 2.44.0 (2025-11-12)

### Feat

- **login_management**: add verification by email

## 2.43.0 (2025-11-11)

### Feat

- **manage_logins**: allow user to assign email as primary

### Fix

- **manage_logins**: fix remove email option

### Refactor

- **mla_sync**: refactor mla sync to handle edge cases

## 2.42.0 (2025-11-11)

### Feat

- **manage_login**: new facility to add and remove secondary email addresses
- **login_management**: add system for users to manage their login accounts

## 2.41.0 (2025-11-10)

### Feat

- **cilogon**: harvest name of idp on login

## 2.40.0 (2025-11-10)

### Feat

- **cilogon**: harvest email addresses from incoming userinfo
- **rest-api**: add fetch of sub by username lookup

## 2.39.0 (2025-11-10)

### Feat

- **rest-api**: add emails field to rest response

## 2.38.0 (2025-11-10)

### Feat

- **cilogon**: allow redirect to staging site

### Fix

- **comanage**: add recovery from error in comanage import

## 2.37.0 (2025-11-08)

### Feat

- **sync**: add up to sync classes

## 2.36.0 (2025-11-04)

### Feat

- **profiles**: add ability to change user profile picture

### Fix

- **profile**: add various bugfixes to profile display

## 2.35.0 (2025-11-03)

### Feat

- **members-list**: add a /members/ page and refactor newprofile views into separate modules
- **sync**: add arlisna sync and fix mla sync

### Fix

- **linting**: add noqa tc003 to decimal import

## 2.34.0 (2025-11-01)

### Feat

- **profiles**: add msu detection

### Fix

- **mla**: put mla credentials in a secret
- **sync**: update sync_ids every time, rather than relying on database, in case recinded

## 2.33.0 (2025-10-30)

### Feat

- **sync**: allow mla search to use multiple emails from comanager

## 2.32.1 (2025-10-30)

### Fix

- **urls**: change member to members

## 2.32.0 (2025-10-30)

### Feat

- **profiles**: add mla membership to profile page and sync on page load

### Fix

- **profiles**: change display of commons groups to align with academic interests
- **profiles**: change pluralisation of "slides"
- **sync**: update external sync logging in test command and Role str representatio
- **comanage**: fix bug in import of duplicate primary keys

## 2.31.0 (2025-10-29)

### Feat

- **comanage**: write comanage import commands

## 2.30.5 (2025-10-07)

### Fix

- **oauth**: add additional logging to determine malfunction in PHP interaction

## 2.30.4 (2025-09-29)

### Fix

- **stats**: relocate module after refactor

## 2.30.3 (2025-08-15)

### Fix

- **middleware/oauth**: fix security issues identified by llm

## 2.30.2 (2025-08-14)

### Fix

- **views**: remove erroneous security warning comment
- **views**: add transaction atomiticy to avoid race condition

## 2.30.1 (2025-08-08)

### Fix

- **mastodon**: fix mastodon formatting and add nocache option for debugging
- **citeproc**: remove unnecessary logging
- **base-template**: change base to load bootstrap first in order to fix the override resetting all colors
- **mysql**: add further handling in case mysql database is down

## 2.30.0 (2025-08-06)

### Feat

- **registration**: add registration form

## 2.29.2 (2025-07-21)

### Fix

- **health-check**: remove debug log

## 2.29.1 (2025-07-21)

### Fix

- **health-check**: stop middleware running on healthcheck, as this relies on the cache

## 2.29.0 (2025-07-18)

### Feat

- **logging**: try sentry logging feature
- **logging**: structured logging for all apps
- **webhook**: add webhook into association flow
- **debug**: add additional cilogon debug info
- **webhook**: more work on webhook polling
- **association-service**: add new confirmation page and fix email logic
- **cilogon**: add secure aes-encrypted exchange of userinfo
- **cilogon**: fix JWTClaims checking
- **cilogon**: add ability to decode passed userinfo

### Fix

- **logging**: add debug logging throughout views
- **logging**: change level of citeproc warning to debug
- **api**: add slug and name to groups api call to fix groups list
- **cilogon**: check session after get parameter for new signup
- **cilogon**: make sub unique
- **cilogon**: handle unicodedecodeerror
- **cilogon**: attempt to fix refresh token bug
- **cilogon**: attempt fix for refresh bug
- **cilogon**: set middleware to wipe session
- **cilogon**: handle arbitrary failures in refresh token middleware
- **cilogon**: fix middleware access to non-existent member
- **rest-api**: fixes to email visibility and serialization
- **email**: fix email host string and inject request object into context
- **email**: fix cilogon association email
- **email**: fix sparkpost url mangling
- **email**: fix to sparkpost url mangling
- **association-service**: change image url src to s3 rather than local static url
- **cilogon**: change next parameter to callback_next
- **cilogon**: fix redirect logic
- **cilogon**: fix to redirect logic
- **oauth**: fix forwarding logging
- **logging**: change loglevel

### Refactor

- **cilogon**: refactor code for fetching userinfo

## 2.28.0 (2025-07-17)

### Feat

- **cilogon**: fix JWTClaims checking
- **cilogon**: add ability to decode passed userinfo

### Refactor

- **cilogon**: refactor code for fetching userinfo

## 2.27.2 (2025-07-17)

### Fix

- **logging**: add debug logging throughout views

## 2.27.1 (2025-07-16)

### Fix

- **logging**: change level of citeproc warning to debug

## 2.27.0 (2025-07-16)

### Feat

- **logging**: try sentry logging feature

## 2.26.1 (2025-07-15)

### Fix

- **api**: add slug and name to groups api call to fix groups list

## 2.26.0 (2025-07-15)

### Feat

- **logging**: structured logging for all apps

## 2.25.2 (2025-07-04)

### Fix

- **cilogon**: check session after get parameter for new signup

## 2.25.1 (2025-07-03)

### Fix

- **cilogon**: make sub unique

## 2.25.0 (2025-07-01)

### Feat

- **webhook**: add webhook into association flow

## 2.24.1 (2025-06-30)

### Fix

- **cilogon**: handle unicodedecodeerror

## 2.24.0 (2025-06-30)

### Feat

- **debug**: add additional cilogon debug info

## 2.23.4 (2025-06-25)

### Fix

- **cilogon**: attempt to fix refresh token bug

## 2.23.3 (2025-06-25)

### Fix

- **cilogon**: attempt fix for refresh bug

## 2.23.2 (2025-06-25)

### Fix

- **cilogon**: set middleware to wipe session

## 2.23.1 (2025-06-25)

### Fix

- **cilogon**: handle arbitrary failures in refresh token middleware

## 2.23.0 (2025-06-25)

### Feat

- **webhook**: more work on webhook polling

### Fix

- **cilogon**: fix middleware access to non-existent member

## 2.22.4 (2025-06-17)

### Fix

- **rest-api**: fixes to email visibility and serialization

## 2.22.3 (2025-06-16)

### Fix

- **email**: fix email host string and inject request object into context

## 2.22.2 (2025-06-16)

### Fix

- **email**: fix cilogon association email

## 2.22.1 (2025-06-16)

### Fix

- **email**: fix sparkpost url mangling
- **email**: fix to sparkpost url mangling
- **association-service**: change image url src to s3 rather than local static url

## 2.22.0 (2025-06-13)

### Feat

- **association-service**: add new confirmation page and fix email logic

## 2.21.0 (2025-06-13)

### Feat

- **cilogon**: add secure aes-encrypted exchange of userinfo

## 2.20.1 (2025-06-13)

### Refactor

- **cilogon**: refactor code for fetching userinfo

## 2.20.0 (2025-06-11)

### Feat

- **cilogon**: fix JWTClaims checking

## 2.19.0 (2025-06-11)

### Feat

- **cilogon**: add ability to decode passed userinfo

## 2.18.7 (2025-06-10)

### Fix

- **cilogon**: change next parameter to callback_next

## 2.18.6 (2025-06-10)

### Fix

- **cilogon**: fix redirect logic

## 2.18.5 (2025-06-10)

### Fix

- **cilogon**: fix to redirect logic

## 2.18.4 (2025-06-10)

### Fix

- **oauth**: fix forwarding logging

## 2.18.3 (2025-06-10)

### Fix

- **logging**: change loglevel

## 2.18.2 (2025-06-09)

### Fix

- **cilogon**: change schema to https

## 2.18.1 (2025-06-09)

### Fix

- **cilogon**: fix missing requirement

## 2.18.0 (2025-06-09)

### Feat

- **cilogon**: further work on association service
- **association**: initial work on association service
- **cilogon**: re-sync external memberships on login
- **rest-api**: add mla member status to api
- **mla-api**: add mla api functionality
- **rest-api**: add swagger docs
- **rest-api**: add options support for logout
- **rest-api**: add logout endpoint
- **cilogon**: add tokens api endpoint and token revocation on logout
- **cilogon**: add validation of next_url to constrained whitelist
- **rest-api**: add subs endpoint
- **rest-api**: add group endpoint
- **REST-API**: new rest api application and authentication system
- **oauth**: add basic cilogon code as part of idms2

### Fix

- **cilogon**: move email module
- **rest-api**: fix rest api group detail view error
- **rest-api**: change hidden group to display 404 to non-authorized user
- **rest-api**: change all rest urls to be consistent. refactor
- **oauth**: further cilogon integrations
- **rest-api**: hide email to unathenticated api users
- **rest-api**: additional work on the rest api

### Refactor

- **rest-api**: improvements to rest api
- **mla-sync**: clean up and refactor mla sync class
- **cilogon**: add todos
- **cilogon**: major refactor and rework of middleware and logout logic
- **cilogon**: refactor views for readability
- **rest-api**: refactor to use native drf style
- **rest-api**: many tidy-ups to rest api

## 2.17.0 (2025-04-24)

### Feat

- **dashboard**: add table and csv download
- **dashboard**: change password system and exclude useless emails

## 2.16.2 (2025-04-24)

### Fix

- **dashboard**: fix syntax in build_stats

## 2.16.1 (2025-04-22)

### Fix

- **dashboard**: fix mobile table width on stats
- **styles**: remove gemfile lock

## 2.16.0 (2025-04-22)

### Feat

- **dashboard**: add table and csv download
- **dashboard**: change password system and exclude useless emails

## 2.15.2 (2025-04-20)

### Fix

- **dashboard**: fix resource hog query

## 2.15.1 (2025-04-20)

### Fix

- **dashboard**: remove command from dockerfile

## 2.15.0 (2025-04-20)

### Feat

- **dashboard**: accelerate dashboard loading by pre-generating results

## 2.14.1 (2025-04-20)

### Fix

- **models**: linting fix

## 2.14.0 (2025-04-20)

### Feat

- **dashboard**: add institutions to map
- **dashboard**: add maps to dashboard

### Fix

- **dashboard**: rewrite and optimize function to retrieve wordpress users and associated annotations

### Refactor

- **dashboard**: move local data generation to new function

## 2.13.1 (2025-04-19)

### Fix

- **dashboard**: rewrite and optimize function to retrieve wordpress users and associated annotations

## 2.13.0 (2025-04-19)

### Feat

- **dashboard**: add maps to dashboard

### Refactor

- **dashboard**: move local data generation to new function

## 2.12.1 (2025-04-19)

### Fix

- **ror**: fixes ROR import bugs
- **dashboard**: fix problematic static access paths

## 2.12.0 (2025-04-19)

### Feat

- **ror**: add ROR import
- **dashboard**: add initial work on dashboard

### Fix

- **ror**: remove limit

## 2.11.1 (2025-04-18)

### Fix

- **works**: fix works display and add various formatting tweaks to bullets and titles

## 2.11.0 (2025-04-17)

### Feat

- **works**: add links to citations
- **commands**: add csv export command for users
- **works**: rewrite of charts to optimize, use kc color scheme, and alphabetically order legend

### Fix

- **works**: move styles to root to speed deploy
- **base**: add version to css loader so that stylesheets are not cached between releases

### Perf

- **stats**: optimise csv generation

## 2.10.0 (2025-04-16)

### Feat

- **works**: rewrite of charts to optimize, use kc color scheme, and alphabetically order legend

## 2.9.0 (2025-04-15)

### Feat

- **works**: change chart to stacked

## 2.8.0 (2025-04-15)

### Feat

- **works**: add graph of works by year

## 2.7.0 (2025-04-15)

### Feat

- **works**: pluralize works title headings
- **health**: add additional information on redis, databases, etc. to healthcheck

### Fix

- **works**: remive redundant date field from citeproc parsing

## 2.6.0 (2025-04-15)

### Feat

- **versioning**: switch to commitizen versioning everywhere

## 2.5.3 (2025-04-14)

### Refactor

- **works**: rewrite of works module and tests to use pydantic for api parsing

## 2.5.2 (2025-04-12)

### Fix

- **works**: fix incorrect location

## 2.5.1 (2025-04-12)

### Fix

- **works**: use settings.STATICFILES_DIRS for static file locations

## 2.5.0 (2025-04-12)

### Feat

- **works**: add ability to change reference style

## 2.4.0 (2025-04-11)

### Feat

- **works**: add csl for citation formatting

## 2.3.0 (2025-04-10)

### Feat

- **works**: add ability to hide specific works

### Fix

- **works**: when editing works, tick all checkboxes by default
- **errors**: change error pages to use correct html layout

## 2.2.1 (2025-04-10)

### Fix

- **works**: fix nonetype handling bug in json parsing

## 2.2.0 (2025-04-09)

### Feat

- **works**: make kc works entries sortable by section and also allow sections to be hidden

## 2.1.0 (2025-04-08)

### Feat

- **settings**: remove compressor and rcssmin

### Fix

- **edit**: show form errors alongside fields
- **edit**: allow academic interests list to be empty

## 2.0.0 (2025-04-08)

### BREAKING CHANGE

- This commit moves the URL structure from /profiles/ to /. It therefore breaks anything relying on that structure.

### Feat

- **profiles**: make profiles reorderable
- **edit**: add styling for movable blocks
- **edit**: make profile items hideable and sortable
- **csrf**: add csrf reasons
- **urls**: move profiles to root of application
- **login**: add login button to homepage

### Fix

- **profiles**: move some htmx to main template
- **mastodon**: correct mastodon hide variable information
- **blog_posts**: fix incorrect dictionary access to profile object
- **mysql_data**: change mysql_data processing
- **csrf**: add trusted origins
- **csrf**: change csrf settings so test pass
- **csrf**: remove session configuration options which were causing csrf errors
- **js**: remove unneeded js
- **mysql_data**: correct link with new structure
- **base**: remove erroneous use of jquery in htmx return for mastodon_feed
- **edit_profile**: remove htmx boost from submit button to avoid 403 csrf errors
- **custom_login**: fix bug with error handling on API request
- **base-requirements**: limit smart_open requirement to aws

## 1.3.2 (2025-04-07)

### Fix

- **profiles**: move some htmx to main template

## 1.3.1 (2025-04-07)

### Fix

- **mastodon**: correct mastodon hide variable information
- **blog_posts**: fix incorrect dictionary access to profile object

## 1.3.0 (2025-04-07)

### Feat

- **profiles**: make profiles reorderable
- **edit**: add styling for movable blocks

## 1.2.0 (2025-04-03)

### Feat

- **edit**: make profile items hideable and sortable

## 1.1.4 (2025-04-03)

### Fix

- **mysql_data**: change mysql_data processing

## 1.1.3 (2025-04-02)

### Fix

- **csrf**: add trusted origins

## 1.1.2 (2025-04-02)

### Fix

- **csrf**: change csrf settings so test pass

## 1.1.1 (2025-04-02)

### Fix

- **csrf**: remove session configuration options which were causing csrf errors

## 1.1.0 (2025-04-02)

### Feat

- **csrf**: add csrf reasons

### Fix

- **js**: remove unneeded js

## 1.0.0 (2025-04-02)

### BREAKING CHANGE

- This commit moves the URL structure from /profiles/ to /. It therefore breaks anything relying on that structure.

### Feat

- **urls**: move profiles to root of application

### Fix

- **mysql_data**: correct link with new structure
- **base**: remove erroneous use of jquery in htmx return for mastodon_feed
- **edit_profile**: remove htmx boost from submit button to avoid 403 csrf errors

## 0.12.0 (2025-04-02)

### Feat

- **login**: add login button to homepage

## 0.11.2 (2025-04-02)

### Fix

- **custom_login**: fix bug with error handling on API request
- **base-requirements**: limit smart_open requirement to aws

## 0.11.1 (2025-04-02)

### Fix

- **middleware**: add error handling if wordpress database is not available
- **styles**: wrap long urls

## 0.11.0 (2025-04-01)

### Feat

- **auth**: add logout support

### Fix

- **settings**: change tinymce base url to point to final static files location

## 0.10.0 (2025-04-01)

### Feat

- **edit**: basic edit profile functionality

### Fix

- **urls**: remove sso urls

## 0.9.0 (2025-03-31)

### Feat

- **sidebar**: seperate sidebar into different nav section and add links

## 0.8.1 (2025-03-28)

### Fix

- **middleware**: wordpress login/logout fixes
- **profile**: handle logged_in_user_is_profile identity between user and profile

## 0.8.0 (2025-03-28)

### Feat

- **profile**: add favicon
- **middleware**: wordpress login/logout improvements

## 0.7.0 (2025-03-28)

### Feat

- **errors**: add better formatted 404, 403, and 500 error handling
- **profile**: delete old theme, rework tests, add new htmx endpoints
- **profile**: change font to atkinson hyperlegible throughout for accessibility (#62)

### Fix

- **sql_import**: fix for latest sqloxide layout

## 0.6.3 (2025-03-27)

### Fix

- **import_cover_images**: fixes to cover image import to allow for pathlib.path support

## 0.6.2 (2025-03-27)

### Fix

- **import_profile_images**: fixes for pathlib.Path version of script

## 0.6.1 (2025-03-27)

### Fix

- **import_profile_images**: fix bad path construction

## 0.6.0 (2025-03-25)

### Feat

- **import**: add smart_open to handle s3 files as well as local

## 0.5.0 (2025-03-24)

### Feat

- **import**: add cmdline argument

## 0.4.0 (2025-03-21)

### Feat

- **healthcheck**: add heartbeat

## 0.3.1 (2025-03-20)

### Fix

- **production**: fixes to various components detected during production build

## 0.3.0 (2025-03-19)

### Feat

- **api.py**: add fast-fail situation for when MySQL database is not available
- **theme**: use new theme by default
- **new-theme**: add new theme (#40)

### Fix

- **asgi**: Remove asgi and wsgi files (#41)

## 0.2.0 (2025-03-10)

### Feat

- first commit

### Fix

- **README**: update coverage badge
- **tests**: add lcov generation in test CI
- **__init__**: no encoding needed for binary open
- **tests**: change imports
- **Debug**: remove custom debug panel and reinstate defaults as we are now running async
- **README**: inline coverage
- **README**: more coverage
- **HTML**: linting fixes
- **github**: adjust action
- **HTML**: adjust for linting
- **README**: Add test coverage
- **HTML**: cleanup mysql_data.html for linting
- **HTML**: more inline styles of base.html for linting
- **HTML**: adjust inline styles of base.html for linting
- **HTML**: adjust formatting of base.html for linting
- **HTML**: adjust formatting of base.html for linting
- **HTML**: adjust formatting of profile_info.html for linting
- **HTML**: adjust formatting of profile.html for linting
- **CI**: tell dependabot to ignore rcssmin versions
- **requirements**: reduce rcssmin for compat with django-compressor
- **CI**: rename test phase
- **tests**: test fixes and updates to CI
- **CI**: change import for new structure
- **CI**: Remove redundant field creation and deletion in migrations
- **CI**: alter migrations
- **CI**: alter migrations
- **CI**: Further CI fixes
- **CI**: More CI fixes
- **CI**: Change app name and Docker config
- **CI**: Change app name in LOCAL_APPS to fix import error
- **CI**: Add DJANGO_SETTINGS_MODULE to github env
- add transaction.atomic to main method for speedup
- change scope of already_printed to remove duplicate unhandled errors
- Remove duplicate README sections
