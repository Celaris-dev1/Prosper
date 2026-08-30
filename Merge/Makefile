.PHONY: build run test vet fmt clean dashboard cli vscode install-models e2e

BINARY := bin/merge-server
GOFLAGS := -trimpath

build:
	@mkdir -p bin
	go build $(GOFLAGS) -o $(BINARY) ./cmd/merge-server

run: build
	./$(BINARY) --addr :8080 --repo .

test:
	go test ./...

vet:
	go vet ./...

fmt:
	gofmt -s -w .

clean:
	rm -rf bin/

# ---- frontends (Bun) ----
dashboard:
	cd frontend/dashboard && bun install && bun run build

cli:
	cd frontend/cli && bun install && bun run build

vscode:
	cd frontend/vscode && bun install && bun run build

# ---- ops ----
install-models:
	bash scripts/setup-models.sh

e2e:
	bash e2e-tests/run.sh
