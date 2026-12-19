---
name: go-clean-concurrency-services
description: "Use when building Go 1.23+ HTTP or ConnectRPC services. Propagate context cancellation, bound concurrency with errgroup, wire sqlc and pgxpool, log JSON with slog and handle graceful shutdown on signals."
---

# Go Clean Concurrency & Production Services

## When to Use
- Designing Go 1.23+ HTTP (`net/http` enhanced routing, Chi) or ConnectRPC microservices.
- Coordinating fan-out I/O with strict cancellation and bounded worker pools (`errgroup`).
- Wiring compile-time type-safe Postgres persistence via `sqlc` and `pgx/v5/pgxpool`.
- Enforcing structured `log/slog` observability and zero-dropped-request graceful shutdowns.

## Architecture & Core Patterns
1. **Consumer-Owned Interfaces**: Define small interfaces (`OrderStore`, `PaymentGateway`) inside the `service` package that consumes them—never export giant Java-style interfaces from infrastructure packages. Accept interfaces; return concrete structs.
2. **Strict Context Discipline**: Pass `ctx context.Context` as the first argument across every handler, use case, and repository call. Never store a `context.Context` inside a struct, and never spawn detached `go fn()` routines without tying cancellation or drain deadlines to a parent lifecycle.
3. **Bounded Parallelism**: Replace unbounded goroutine loops with `errgroup.WithContext(ctx)` plus `g.SetLimit(n)` so downstream databases and upstream APIs cannot be overwhelmed under traffic spikes.
4. **Explicit Pool & Server Timeouts**: Configure `http.Server` with `ReadHeaderTimeout`, `ReadTimeout`, `WriteTimeout`, and `IdleTimeout` (defending against Slowloris), paired with tuned `pgxpool.Config` bounds.

## Implementation Blueprints

### 1. Layered Service with Bounded `errgroup` & `pgx.Tx`
```go
package orders
import ( "context"; "errors"; "fmt"; "log/slog"; "github.com/jackc/pgx/v5"; "github.com/jackc/pgx/v5/pgxpool"; "golang.org/x/sync/errgroup" )
var ErrNotFound = errors.New("order not found")
type Store interface {
	GetOrder(ctx context.Context, id string) (Order, error)
	GetLineItems(ctx context.Context, orderID string) ([]LineItem, error)
	InsertAudit(ctx context.Context, tx pgx.Tx, orderID, action string) error
}
type Order struct {
	ID         string     `json:"id"`
	CustomerID string     `json:"customer_id"`
	Status     string     `json:"status"`
	Items      []LineItem `json:"items"`
}
type LineItem struct {
	SKU      string `json:"sku"`
	Quantity int32  `json:"quantity"`
}
type Service struct {
	pool  *pgxpool.Pool
	store Store
	log   *slog.Logger
}

func NewService(pool *pgxpool.Pool, store Store, log *slog.Logger) *Service {
	return &Service{pool: pool, store: store, log: log}
}

// HydrateBatch fetches multiple orders concurrently with a hard concurrency cap.
func (s *Service) HydrateBatch(ctx context.Context, ids []string) ([]Order, error) {
	results := make([]Order, len(ids))
	g, gctx := errgroup.WithContext(ctx)
	g.SetLimit(8) // Hard concurrency ceiling preventing pgxpool starvation

	for i, id := range ids {
		g.Go(func() error {
			ord, err := s.store.GetOrder(gctx, id)
			if err != nil {
				return fmt.Errorf("fetch order %s: %w", id, err)
			}
			items, err := s.store.GetLineItems(gctx, id)
			if err != nil {
				return fmt.Errorf("fetch items %s: %w", id, err)
			}
			ord.Items = items
			results[i] = ord
			return nil
		})
	}
	if err := g.Wait(); err != nil {
		return nil, err
	}
	return results, nil
}

// RecordTransition executes atomic state changes inside a managed pgx transaction.
func (s *Service) RecordTransition(ctx context.Context, orderID, action string) error {
	tx, err := s.pool.BeginTx(ctx, pgx.TxOptions{})
	if err != nil {
		return fmt.Errorf("begin tx: %w", err)
	}
	defer func() { _ = tx.Rollback(ctx) }()

	if err := s.store.InsertAudit(ctx, tx, orderID, action); err != nil {
		return fmt.Errorf("insert audit: %w", err)
	}
	return tx.Commit(ctx)
}
```

### 2. Go 1.23+ HTTP Wiring, `pgxpool` Tuning & Graceful Signal Shutdown
```go
package main

import ( "context"; "encoding/json"; "errors"; "log/slog"; "net/http"; "os"; "os/signal"; "syscall"; "time"; "github.com/jackc/pgx/v5/pgxpool" )

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	cfg, err := pgxpool.ParseConfig(os.Getenv("DATABASE_URL"))
	if err != nil {
		logger.Error("invalid DATABASE_URL", "err", err)
		os.Exit(1)
	}
	cfg.MaxConns = 25
	cfg.MinConns = 4
	cfg.MaxConnLifetime = 30 * time.Minute
	cfg.HealthCheckPeriod = 30 * time.Second

	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		logger.Error("connect postgres failed", "err", err)
		os.Exit(1)
	}
	defer pool.Close()

	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, r *http.Request) {
		if err := pool.Ping(r.Context()); err != nil {
			http.Error(w, "db unavailable", http.StatusServiceUnavailable)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(map[string]string{"status": "ok"})
	})

	srv := &http.Server{
		Addr:              ":8080",
		Handler:           mux,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      15 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	go func() {
		logger.Info("listening", "addr", srv.Addr)
		if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			logger.Error("server crashed", "err", err)
			stop()
		}
	}()

	<-ctx.Done()
	shutdownCtx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	if err := srv.Shutdown(shutdownCtx); err != nil {
		logger.Error("graceful shutdown failed", "err", err)
	}
}
```

## Anti-Patterns to Avoid
- **Unbounded `go func()` in request handlers**: Leaks goroutines when clients disconnect and exhausts `pgxpool` connections. Always bound concurrency with `errgroup.SetLimit` or worker channels.
- **Zero-timeout `http.DefaultServer` / `http.DefaultClient`**: Vulnerable to Slowloris socket exhaustion and hung upstream sockets. Set explicit `ReadHeaderTimeout` and `http.Client{Timeout: ...}`.
- **Using request `r.Context()` for post-response background work**: `r.Context()` cancels immediately once the HTTP handler returns. Use a bounded worker queue tied to the application shutdown context instead.
- **Swallowing `sql.ErrNoRows` / `pgx.ErrNoRows` generically**: Translate `errors.Is(err, pgx.ErrNoRows)` into typed domain errors (`ErrNotFound`) at the repository boundary.

## Verification Commands
```bash
sqlc generate && sqlc vet
go vet ./...
go test -race -shuffle=on -count=1 ./...
golangci-lint run ./...
```
