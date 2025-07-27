# vehicle-parking-app-v1
A multi-user Flask-based 4-wheeler parking management system with admin and user dashboards, automated spot allocation, and real-time availability tracking. Built with SQLite, Jinja2, HTML/CSS, and Bootstrap.

## API Integration - Milestone

### Summary
Implemented JSON-based APIs for parking lots, spots, and reservations with proper authentication and error handling.
rnisha#9026
### API Endpoints
- GET /api/lots - List all parking lots with details and available spots.
- GET /api/lots/<lot_id>/spots - List all spots for a given lot.
- GET /api/reservations - List reservations for logged-in user or all if admin.
- POST /api/reservations - Create a new reservation.
- POST /api/reservations/<reservation_id>/cancel - Cancel a reservation.

### Testing
- Created automated test script `api_test.py` covering all key API endpoints and scenarios.
- Initial test failures due to UNIQUE constraint on admin username resolved by cleaning database state in test setup.
- All tests now pass successfully.

### Recommendations
- Keep `api_test.py` for future regression testing and maintenance.
- If removing `api_test.py`, ensure to maintain testing coverage through other means.

### Issues Encountered and Resolutions
- **Issue 1:** UNIQUE constraint failed on admin.username during test setup.
  - **Cause:** Attempted to insert duplicate admin user in test database.
  - **Resolution:** Dropped all tables and deleted existing admin users before adding new ones in test setup to ensure clean state.

- **Issue 2:** Initial search_code for "route" returned no results.
  - **Cause:** Routes defined manually in app.py without explicit "route" keyword in other files.
  - **Resolution:** Manually inspected app.py to understand route definitions.

- **Issue 3:** Read file controllers/routes.py returned no content.
  - **Cause:** File was empty or unreadable.
  - **Resolution:** Focused on app.py for route and API implementation.

- **Issue 4:** Initial automated tests failed due to database state issues.
  - **Cause:** Database not properly reset between tests.
  - **Resolution:** Updated test setup to drop all tables and clean database before each test.

- **Issue 5:** Difficulty editing README.md due to file write errors.
  - **Cause:** Possibly file permission or editor integration issues.
  - **Resolution:** Used create_file to overwrite README.md with updated content.

- **Issue 6:** Connecting Git repository to VS Code encountered issues.
  - **Cause:** Integration or configuration problems between Git and VS Code.
  - **Resolution:** verifying Git installation and VS Code Git extension settings.

### **Issue 7:** SQLAlchemy warning due to `SQLALCHEMY_TRACK_MODIFICATIONS` not being set explicitly.
- **Cause:** By default, SQLAlchemy tracks all object modifications in memory to emit signals. If this configuration is not explicitly set, it triggers the following warning on app startup:
  > _"SQLALCHEMY_TRACK_MODIFICATIONS adds significant overhead and will be disabled by default in the future. Set it explicitly to suppress this warning."_

- **Resolution:** Added the following line to the Flask app configuration:
  ```python
  app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False