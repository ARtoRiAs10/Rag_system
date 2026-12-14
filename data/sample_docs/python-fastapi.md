# Building APIs with Python and FastAPI

FastAPI is a modern Python web framework for building APIs with type hints.
Request and response bodies are validated automatically with Pydantic
models, and OpenAPI documentation is generated from the type annotations.
FastAPI runs on Starlette and Uvicorn, supports asynchronous handlers, and
provides dependency injection for database sessions and authentication.
Good API design includes consistent error responses, pagination on list
endpoints, and health check endpoints for load balancers. Tests with
TestClient exercise the real application over HTTP semantics without
starting a server. SQLAlchemy is commonly used as the ORM layer with
explicit session management per request.
