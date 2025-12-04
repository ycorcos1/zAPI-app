.PHONY: dev build test clean prod build-prod push migrate

# =============================================================================
# Development Commands
# =============================================================================

# Run docker-compose with hot reload for local development
dev:
	docker-compose up

# Build development docker images
build:
	docker-compose build

# Run pytest test suite
test:
	docker-compose run --rm api pytest -v

# Stop and remove containers
clean:
	docker-compose down -v

# Run database migrations (dev)
migrate:
	docker-compose exec api alembic upgrade head

# =============================================================================
# Production Commands
# =============================================================================

# Build production Docker image
build-prod:
	docker build -t zapi:latest --target production .

# Run production-like stack locally for testing
prod:
	docker-compose -f docker-compose.prod.yml up --build

# Stop production stack
prod-down:
	docker-compose -f docker-compose.prod.yml down -v

# Push to ECR (requires AWS_ACCOUNT_ID and AWS_REGION env vars)
push:
ifndef AWS_ACCOUNT_ID
	$(error AWS_ACCOUNT_ID is not set)
endif
ifndef AWS_REGION
	$(error AWS_REGION is not set)
endif
	aws ecr get-login-password --region $(AWS_REGION) | docker login --username AWS --password-stdin $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com
	docker tag zapi:latest $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/zapi:latest
	docker push $(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/zapi:latest
