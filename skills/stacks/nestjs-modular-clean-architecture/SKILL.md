---
name: nestjs-modular-clean-architecture
description: "Use when structuring NestJS services with modular Clean Architecture. Isolate domain ports from application and infrastructure code, validate DTOs with Zod or ValidationPipe and wire Guards, Interceptors and RFC 9457 exception filters."
---

# NestJS Modular Clean Architecture

## When to Use
- Designing modular monoliths or enterprise Node/TypeScript services on NestJS without coupling domain logic to decorators or ORM entities.
- Enforcing strict inward dependency rules (`presentation` / `infrastructure` -> `application` -> `domain`).
- Standardizing NestJS execution pipelines: Guards (auth/RBAC), Interceptors (telemetry/timeouts), Pipes (Zod/DTO validation), and Exception Filters (RFC 9457 Problem Details).
- Running sub-millisecond unit tests on application use cases without booting `NestFactory` or a database.

## Architecture & Core Patterns
1. **Pure Domain Core**: `domain/` classes, value objects, domain errors, and repository interfaces MUST contain zero `@nestjs/*`, `typeorm`, `prisma`, or `drizzle` imports. Bind interfaces across layers using `Symbol` injection tokens (`export const SUBSCRIPTION_REPO = Symbol("SUBSCRIPTION_REPO")`).
2. **Module Encapsulation**: Every bounded context (`BillingModule`, `IdentityModule`) exports *only* public application facades/use-cases—never export internal ORM repositories for sibling modules to query directly.
3. **Pipeline Responsibility Separation**:
   - **Guards (`CanActivate`)**: Authentication and RBAC authorization (`401` / `403`).
   - **Interceptors (`NestInterceptor`)**: Cross-cutting observability, request correlation timing, and timeouts.
   - **Pipes (`PipeTransform`)**: Untrusted payload parsing and stripping (`ZodValidationPipe` or `ValidationPipe` with `whitelist: true, forbidNonWhitelisted: true`).
   - **Exception Filters (`ExceptionFilter`)**: Translating pure domain errors into RFC 9457 HTTP Problem JSON.

## Implementation Blueprints

### 1. Pure Domain Port, Application Use Case & Module DI Wiring
```typescript
import { Inject, Injectable, Module } from "@nestjs/common";
// --- domain/subscription.ts (Zero Nest/ORM imports in real files) ---
export class QuotaExceededDomainError extends Error {
  constructor(public readonly tenantId: string, public readonly limit: number) {
    super(`Tenant ${tenantId} reached seat limit (${limit})`);
  }
}
export interface SubscriptionSnapshot {
  tenantId: string;
  activeSeats: number;
  maxSeats: number;
}
export const SUBSCRIPTION_REPO = Symbol("SUBSCRIPTION_REPO");
export interface SubscriptionRepositoryPort {
  findByTenant(tenantId: string): Promise<SubscriptionSnapshot | null>;
  incrementSeat(tenantId: string): Promise<SubscriptionSnapshot>;
}
// --- application/allocate-seat.usecase.ts ---
@Injectable()
export class AllocateSeatUseCase {
  constructor(
    @Inject(SUBSCRIPTION_REPO) private readonly repo: SubscriptionRepositoryPort
  ) {}
  async execute(tenantId: string): Promise<SubscriptionSnapshot> {
    const sub = await this.repo.findByTenant(tenantId);
    if (!sub) throw new Error(`Missing subscription for ${tenantId}`);
    if (sub.activeSeats >= sub.maxSeats) {
      throw new QuotaExceededDomainError(tenantId, sub.maxSeats);
    }
    return this.repo.incrementSeat(tenantId);
  }
}
// --- billing.module.ts ---
@Injectable()
class PostgresSubscriptionRepository implements SubscriptionRepositoryPort {
  async findByTenant(tenantId: string): Promise<SubscriptionSnapshot | null> {
    return { tenantId, activeSeats: 4, maxSeats: 10 };
  }
  async incrementSeat(tenantId: string): Promise<SubscriptionSnapshot> {
    return { tenantId, activeSeats: 5, maxSeats: 10 };
  }
}
@Module({
  providers: [
    AllocateSeatUseCase,
    { provide: SUBSCRIPTION_REPO, useClass: PostgresSubscriptionRepository },
  ],
  exports: [AllocateSeatUseCase], // Export ONLY the application use case, never the repo!
})
export class BillingModule {}
```

### 2. Zod Validation Pipe, RBAC Guard & RFC 9457 Domain Exception Filter
```typescript
import {ArgumentsHost, BadRequestException, CanActivate, Catch, ExceptionFilter, ExecutionContext, ForbiddenException, HttpException, HttpStatus, Injectable, PipeTransform} from "@nestjs/common";
import type { ZodSchema } from "zod";
import { QuotaExceededDomainError } from "./billing";
export class ZodValidationPipe<T> implements PipeTransform<unknown, T> {
  constructor(private readonly schema: ZodSchema<T>) {}
  transform(value: unknown): T {
    const parsed = this.schema.safeParse(value);
    if (!parsed.success) {
      throw new BadRequestException({
        title: "Validation Failed",
        errors: parsed.error.flatten().fieldErrors,
      });
    }
    return parsed.data;
  }
}
@Injectable()
export class AdminRoleGuard implements CanActivate {
  canActivate(context: ExecutionContext): boolean {
    const req = context.switchToHttp().getRequest<{ user?: { roles?: string[] } }>();
    if (!req.user?.roles?.includes("admin")) {
      throw new ForbiddenException("Admin role required");
    }
    return true;
  }
}
@Catch()
export class ProblemDetailsExceptionFilter implements ExceptionFilter {
  catch(exception: unknown, host: ArgumentsHost): void {
    const ctx = host.switchToHttp();
    const res = ctx.getResponse<{ status: (code: number) => { json: (body: object) => void } }>();
    const req = ctx.getRequest<{ url: string }>();
    if (exception instanceof QuotaExceededDomainError) {
      res.status(HttpStatus.CONFLICT).json({
        type: "https://errors.example.com/quota-exceeded",
        title: "Seat Quota Exceeded",
        status: HttpStatus.CONFLICT,
        detail: exception.message,
        instance: req.url,
      });
      return;
    }
    const status =
      exception instanceof HttpException ? exception.getStatus() : HttpStatus.INTERNAL_SERVER_ERROR;
    const detail =
      exception instanceof HttpException ? exception.message : "Unexpected internal server error";
    res.status(status).json({
      type: "about:blank",
      title: HttpStatus[status] ?? "Error",
      status,
      detail,
      instance: req.url,
    });
  }
}
```

### 3. Isolated Use-Case Unit Test & DI Override Test
```typescript
import { Test } from "@nestjs/testing";
import { AllocateSeatUseCase, QuotaExceededDomainError, SUBSCRIPTION_REPO } from "./billing";
describe("AllocateSeatUseCase", () => {
  it("rejects seat allocation when activeSeats == maxSeats without booting HTTP", async () => {
    const fakeRepo = {
      findByTenant: async (tenantId: string) => ({ tenantId, activeSeats: 5, maxSeats: 5 }),
      incrementSeat: async () => {
        throw new Error("must not increment");
      },
    };
    const moduleRef = await Test.createTestingModule({
      providers: [AllocateSeatUseCase, { provide: SUBSCRIPTION_REPO, useValue: fakeRepo }],
    }).compile();
    const useCase = moduleRef.get(AllocateSeatUseCase);
    await expect(useCase.execute("tenant_1")).rejects.toThrow(QuotaExceededDomainError);
  });
});
```

## Anti-Patterns to Avoid
- **Throwing `HttpException` (`NotFoundException`, `ConflictException`) inside `domain/` or `application/`**: Locks business logic to HTTP transport and breaks reuse across BullMQ workers, CLI jobs, or gRPC handlers.
- **`REQUEST`-scoped providers deep in the dependency tree**: Bubbles request-scoping up to every dependent controller and service, causing per-request DI instantiation overhead. Pass request context explicitly into use-case parameters instead.
- **Circular module dependencies patched with `forwardRef()`**: Indicates broken bounded-context boundaries; extract shared domain events (`EventEmitter2` / outbox) or an orchestration application service.
- **Enabling `ValidationPipe` without `whitelist: true` and `forbidNonWhitelisted: true`**: Allows mass-assignment payloads (`role: "admin"`) to slip past DTO class decorators.

## Verification Commands
```bash
pnpm tsc --noEmit
pnpm jest --runInBand
pnpm eslint "{src,test}/**/*.ts"
```
