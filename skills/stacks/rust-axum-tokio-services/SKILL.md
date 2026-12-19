---
name: rust-axum-tokio-services
description: "Use when building Rust HTTP services with Axum 0.8 and Tokio. Wire {id} routes, FromRef state and Tower middleware, check sqlx queries at compile time, map thiserror to responses and handle cancellation during shutdown."
---

# Rust Axum 0.8 & Tokio Production Services

## When to Use
- Building high-throughput, memory-safe HTTP/JSON APIs on Rust, Tokio, and Axum `0.8+`.
- Wiring compile-time checked Postgres queries with `sqlx` and modular `FromRef` state slices.
- Enforcing Tower timeouts, structured `tracing` spans, and RFC 9457 domain error responses.
- Preventing Tokio async runtime stalls and `tokio::select!` cancellation-safety bugs.

## Architecture & Core Patterns
1. **Axum 0.8 Path Syntax (`{id}` & `{*path}`)**: Axum `0.8` upgraded to `matchit 0.8`—routes MUST use `"/orders/{id}"` and `"/assets/{*path}"`. Legacy `0.7` `/:id` or `/*path` syntax panics at startup.
2. **Modular `FromRef` State Slicing**: Keep top-level `AppState` cheap to `Clone` (wrapping heavy services in `Arc<T>`; `sqlx::PgPool` is already an `Arc` internally) and implement `FromRef<AppState>` so domain handlers extract only the narrow dependencies they need (`State<PgPool>`).
3. **Typed Domain Errors -> `IntoResponse`**: Model domain failures with `thiserror::Error` and map them cleanly into HTTP status codes + structured Problem JSON at the HTTP boundary—never `.unwrap()` or leak raw `sqlx::Error` strings to callers.
4. **Tokio Cancellation & Blocking Hygiene**: Dropping an async future at any `.await` cancels it. Never hold `std::sync::Mutex` across `.await`, offload CPU-heavy work (Argon2 hashing, CSV parsing) to `tokio::task::spawn_blocking`, and commit multi-step DB writes inside a `sqlx::Transaction` (auto-rolls back on drop).

## Implementation Blueprints

### 1. `FromRef` State, `thiserror` -> `IntoResponse`, and Checked `sqlx` Handler
```rust
use axum::{extract::{FromRef, Path, State}, http::StatusCode, response::{IntoResponse, Response}, routing::{get, post}, Json, Router,};
use serde::{Deserialize, Serialize};
use sqlx::{postgres::PgPoolOptions, PgPool};
use std::{sync::Arc, time::Duration};
use tower::ServiceBuilder;
use tower_http::{limit::RequestBodyLimitLayer, timeout::TimeoutLayer, trace::TraceLayer};
use uuid::Uuid;
#[derive(Clone)]
pub struct AppConfig {
    pub service_name: Arc<str>,
}
#[derive(Clone)]
pub struct AppState {
    pub pool: PgPool,
    pub config: AppConfig,
}
impl FromRef<AppState> for PgPool {
    fn from_ref(state: &AppState) -> Self {
        state.pool.clone()
    }
}
#[derive(Debug, thiserror::Error)]
pub enum ApiError {
    #[error("invoice {0} not found")]
    NotFound(Uuid),
    #[error("validation error: {0}")]
    Validation(String),
    #[error("internal database error")]
    Database(#[from] sqlx::Error),
}
#[derive(Serialize)]
struct ProblemDetail<'a> {
    error: &'a str,
    detail: String,
}
impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let (status, code, detail) = match &self {
            Self::NotFound(_) => (StatusCode::NOT_FOUND, "not_found", self.to_string()),
            Self::Validation(_) => (StatusCode::UNPROCESSABLE_ENTITY, "validation_failed", self.to_string()),
            Self::Database(err) => {
                tracing::error!(error = ?err, "database query failed");
                (StatusCode::INTERNAL_SERVER_ERROR, "internal_error", "Internal server error".into())
            }
        };
        (status, Json(ProblemDetail { error: code, detail })).into_response()
    }
}
#[derive(Serialize, sqlx::FromRow)]
pub struct InvoiceDto {
    pub id: Uuid,
    pub customer_email: String,
    pub amount_cents: i64,
}
#[derive(Deserialize)]
pub struct CreateInvoiceReq {
    pub customer_email: String,
    pub amount_cents: i64,
}
async fn get_invoice(
    State(pool): State<PgPool>,
    Path(id): Path<Uuid>,
) -> Result<Json<InvoiceDto>, ApiError> {
    let invoice = sqlx::query_as!(
        InvoiceDto,
        r#"SELECT id, customer_email, amount_cents FROM invoices WHERE id = $1"#,
        id
    )
    .fetch_optional(&pool)
    .await?
    .ok_or(ApiError::NotFound(id))?;
    Ok(Json(invoice))
}
async fn create_invoice(
    State(pool): State<PgPool>,
    Json(req): Json<CreateInvoiceReq>,
) -> Result<(StatusCode, Json<InvoiceDto>), ApiError> {
    if req.amount_cents <= 0 || !req.customer_email.contains('@') {
        return Err(ApiError::Validation("amount_cents > 0 and valid email required".into()));
    }
    let mut tx = pool.begin().await?;
    let created = sqlx::query_as!(
        InvoiceDto,
        r#"INSERT INTO invoices (id, customer_email, amount_cents)
           VALUES ($1, $2, $3)
           RETURNING id, customer_email, amount_cents"#,
        Uuid::now_v7(),
        req.customer_email,
        req.amount_cents
    )
    .fetch_one(&mut *tx)
    .await?;
    tx.commit().await?; // Dropping `tx` on cancellation/early-return safely rolls back
    Ok((StatusCode::CREATED, Json(created)))
}
pub fn build_router(state: AppState) -> Router {
    let middleware = ServiceBuilder::new()
        .layer(TraceLayer::new_for_http())
        .layer(RequestBodyLimitLayer::new(1024 * 1024))
        .layer(TimeoutLayer::new(Duration::from_secs(10)));
    Router::new()
        .route("/v1/invoices", post(create_invoice))
        .route("/v1/invoices/{id}", get(get_invoice)) // Axum 0.8 `{id}` syntax
        .layer(middleware)
        .with_state(state)
}
```

### 2. Pool Initialization & Graceful Tokio Shutdown
```rust
pub async fn run_server(database_url: &str, bind_addr: &str) -> anyhow::Result<()> {
    let pool = PgPoolOptions::new()
        .max_connections(20)
        .acquire_timeout(Duration::from_secs(3))
        .connect(database_url)
        .await?;
    let app = build_router(AppState {
        pool: pool.clone(),
        config: AppConfig { service_name: Arc::from("billing-api") },
    });
    let listener = tokio::net::TcpListener::bind(bind_addr).await?;

    axum::serve(listener, app)
        .with_graceful_shutdown(async {
            let _ = tokio::signal::ctrl_c().await;
            tracing::info!("shutdown signal received, draining in-flight requests");
        })
        .await?;

    pool.close().await;
    Ok(())
}
```

## Anti-Patterns to Avoid
- **Legacy `/:id` or `/*wildcard` routes in Axum 0.8**: Causes immediate runtime panic; always use `/{id}` and `/{*wildcard}`.
- **Extractor ordering bugs**: Body-consuming extractors (`Json<T>`, `Bytes`, `String`) MUST come last in handler signatures; placing `State` or `HeaderMap` after `Json<T>` fails trait resolution.
- **Blocking the Tokio worker pool**: Running `bcrypt`/`argon2`, synchronous `std::fs`, or heavy serialization directly inside an `async fn` starves sibling sockets. Wrap in `tokio::task::spawn_blocking`.
- **Non-cancellation-safe branches inside `tokio::select!`**: Calling multi-step futures like `stream.read_exact` inside a `select!` arm drops partial progress when another branch wins.

## Verification Commands
```bash
SQLX_OFFLINE=true cargo check --all-targets
cargo clippy --all-targets -- -D warnings
cargo test --workspace
cargo sqlx prepare --check
```
