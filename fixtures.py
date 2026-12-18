"""
Pre-built task fixture for Lab 2.2.

In Lab 2.2 the PM agent is not wired up yet. This fixture provides a
realistic two-task list so you can run the Coder agent in isolation and
verify it works end-to-end before the agents are combined in Lab 2.3.

You do not need to modify this file.
"""

from state import CodingTask

SAMPLE_TASKS: list[CodingTask] = [
    {
        "task_id": "task_1",
        "title": "Create Flask app with /health endpoint",
        "description": (
            "Create the file src/app.py. It must:\n"
            "1. Import Flask and create an app instance.\n"
            "2. Define a GET /health route that returns the JSON response "
            '{"status": "ok", "version": "1.0"} with HTTP 200.\n'
            "3. Run the development server on host='0.0.0.0', port=8080 "
            "inside an `if __name__ == '__main__':` guard.\n"
            "Do not add any other routes or imports."
        ),
        "acceptance_criteria": [
            "File src/app.py exists and is syntactically valid Python",
            "GET /health returns HTTP 200",
            "Response body is JSON with keys 'status' and 'version'",
        ],
        "status": "pending",
        "file_path": "src/app.py",
    },
    {
        "task_id": "task_2",
        "title": "Add /items endpoint",
        "description": (
            "Edit src/app.py (which already contains the Flask app and "
            "/health route from task_1). Add:\n"
            "1. A Python list named ITEMS containing exactly 5 dicts, "
            "each with keys 'id' (int, 1–5) and 'name' (str).\n"
            "2. A GET /items route that returns jsonify(ITEMS) with HTTP 200.\n"
            "The /health route must remain unchanged."
        ),
        "acceptance_criteria": [
            "GET /items returns HTTP 200",
            "Response is a JSON array of exactly 5 objects",
            "Each object has integer 'id' and string 'name' keys",
            "GET /health still returns HTTP 200 (regression check)",
        ],
        "status": "pending",
        "file_path": "src/app.py",
    },
]

SAMPLE_TECH_SPEC = """\
## Overview
A small Flask REST API with two endpoints.

## Functional Requirements
- GET /health → {"status": "ok", "version": "1.0"}, HTTP 200
- GET /items  → JSON array of 5 item objects, HTTP 200

## Non-Functional Requirements
- Runs on port 8080
- Python 3.11+, Flask 3.x

## File Structure
- src/app.py — Flask application with both routes

## Constraints & Assumptions
- No database; hardcoded data is acceptable
- No authentication required
"""
