.PHONY: test bench build docker-up

test:
	cd backend && pytest -v

bench:
	python scripts/benchmark_cv.py

build:
	cd frontend && npm run build

docker-up:
	docker compose up --build
