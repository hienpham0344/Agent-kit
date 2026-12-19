---
name: dashboard-tables-charts-architecture
description: "Use when building high-density SaaS analytics dashboards. Combine TanStack Table v8 server-side filtering, virtualized rows and sticky column pinning with URL filter sync, KPI cards and responsive Recharts or Visx charts."
---

# High-Density Dashboard, Data Table & Chart Architecture

## Overview
Architectural standard for data-intensive SaaS workspaces combining **TanStack Table v8**, **TanStack Virtual**, **Recharts / Visx** responsive visualizations, KPI metric strips, and URL-synchronized filter state. Prevents layout shifts (CLS), horizontal scroll bleed on pinned columns, main-thread stalls on 10,000+ row datasets, and desynchronized filter state across browser reloads.

## Architecture & Core Rules
- **Server/Client Data Seam**: Fetch initial paginated rows, facet counts, and KPI aggregates inside React Server Components (or typed query loaders); keep `'use client'` strictly on interactive table grids, chart wrappers, and filter toolbars.
- **Server vs. Virtualized Execution**:
  - Use `manualPagination`, `manualSorting`, and `manualFiltering` when total rows live behind an API/DB cursor.
  - Pair `@tanstack/react-virtual` (`useVirtualizer`) with sticky headers whenever rendering `> 150` rows simultaneously in the viewport.
- **Opaque Sticky Column Pinning**: Every pinned header and cell (`column.getIsPinned()`) must compute `left`/`right` pixel offsets via `column.getStart('left')` / `column.getAfter('right')` and apply an **opaque** semantic background (`bg-background` / `bg-card`) plus higher `z-index` so scrolling text never bleeds underneath.
- **Zero-CLS Numeric & Chart Discipline**: Apply `tabular-nums` to all KPI figures, deltas, timestamps, and numeric cells. Reserve explicit wrapper height (`h-72` or `aspect-[16/7]`) outside `ResponsiveContainer` so charts never collapse to `0px` or jump on mount.

## Production Implementation Blueprints

### 1. TanStack Table v8 with Column Pinning & Row Virtualization
```tsx
// components/dashboard/orders-data-table.tsx
'use client';

import * as React from 'react';
import {
  type Column, type ColumnDef, type ColumnPinningState, type SortingState,
  flexRender, getCoreRowModel, useReactTable,
} from '@tanstack/react-table';
import { useVirtualizer } from '@tanstack/react-virtual';

function getPinningStyles<TData>(column: Column<TData>): React.CSSProperties {
  const pinned = column.getIsPinned();
  if (!pinned) return { width: column.getSize() };
  return {
    position: 'sticky',
    left: pinned === 'left' ? `${column.getStart('left')}px` : undefined,
    right: pinned === 'right' ? `${column.getAfter('right')}px` : undefined,
    width: column.getSize(),
    zIndex: 10,
  };
}

export function OrdersDataTable<TData>({
  columns, data, sorting, onSortingChange,
}: {
  columns: ColumnDef<TData, unknown>[];
  data: TData[];
  sorting: SortingState;
  onSortingChange: (updater: SortingState) => void;
}) {
  const scrollRef = React.useRef<HTMLDivElement>(null);
  const [columnPinning, setColumnPinning] = React.useState<ColumnPinningState>({
    left: ['select', 'orderId'], right: ['actions'],
  });

  const table = useReactTable({
    data, columns,
    state: { sorting, columnPinning },
    manualSorting: true,
    onSortingChange: (u) => onSortingChange(typeof u === 'function' ? u(sorting) : u),
    onColumnPinningChange: setColumnPinning,
    getCoreRowModel: getCoreRowModel(),
  });

  const { rows } = table.getRowModel();
  const rowVirtualizer = useVirtualizer({
    count: rows.length, getScrollElement: () => scrollRef.current, estimateSize: () => 44, overscan: 10,
  });

  return (
    <div ref={scrollRef} className="max-h-[560px] overflow-auto rounded-lg border border-border bg-card">
      <table className="w-full border-separate border-spacing-0 text-sm">
        <thead className="sticky top-0 z-20 bg-muted/95 backdrop-blur-xs">
          {table.getHeaderGroups().map((headerGroup) => (
            <tr key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
                <th key={header.id} style={getPinningStyles(header.column)}
                  className="border-b border-border bg-muted px-3 py-2.5 text-start font-medium text-muted-foreground">
                  {header.isPlaceholder ? null : flexRender(header.column.columnDef.header, header.getContext())}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody style={{ height: `${rowVirtualizer.getTotalSize()}px`, position: 'relative' }}>
          {rowVirtualizer.getVirtualItems().map((virtualRow) => {
            const row = rows[virtualRow.index];
            return (
              <tr key={row.id} data-index={virtualRow.index} ref={rowVirtualizer.measureElement}
                className="group hover:bg-muted/40"
                style={{ position: 'absolute', top: 0, transform: `translateY(${virtualRow.start}px)`, width: '100%', display: 'flex' }}>
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id} style={getPinningStyles(cell.column)}
                    className="truncate border-b border-border/60 bg-card px-3 py-2.5 tabular-nums group-hover:bg-muted">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
```

### 2. Zero-CLS Responsive Chart Container & KPI Card
```tsx
// components/dashboard/revenue-kpi-chart.tsx
'use client';

import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

export interface RevenuePoint { date: string; revenueCents: number; }

export function RevenueKpiChart({
  totalFormatted, deltaPct, series,
}: { totalFormatted: string; deltaPct: number; series: RevenuePoint[] }) {
  const positive = deltaPct >= 0;
  return (
    <section aria-label="Net revenue trend" className="rounded-xl border border-border bg-card p-5">
      <header className="flex items-baseline justify-between gap-4">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Net Revenue</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums text-card-foreground">{totalFormatted}</p>
        </div>
        <span className={`rounded-md px-2 py-0.5 text-xs font-medium tabular-nums ${
          positive ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400' : 'bg-destructive/15 text-destructive'
        }`}>
          {positive ? '+' : ''}{deltaPct.toFixed(1)}%
        </span>
      </header>
      <div className="mt-4 h-64 w-full min-w-0">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={series} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
            <XAxis dataKey="date" tickLine={false} axisLine={false} className="text-xs fill-muted-foreground" />
            <YAxis tickLine={false} axisLine={false} width={56}
              tickFormatter={(v: number) => `$${(v / 100_000).toFixed(0)}k`}
              className="text-xs fill-muted-foreground tabular-nums" />
            <Tooltip contentStyle={{ backgroundColor: 'var(--popover)', borderColor: 'var(--border)', borderRadius: 'var(--radius-md)' }} />
            <Area type="monotone" dataKey="revenueCents" stroke="var(--primary)" fill="var(--primary)" fillOpacity={0.14} />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Defining `columns` inline inside component render without `useMemo` | `useReactTable` rebuilds column models every render, resetting resize/pin geometry and lagging input typing. | Define static `ColumnDef[]` at module scope or memoize with stable dependencies. |
| Using `border-collapse` on tables with `position: sticky` cells | Sticky column borders detach or disappear during horizontal scroll in Chromium and Safari. | Use `border-separate border-spacing-0` and apply explicit bottom/side borders on `th`/`td`. |
| Placing `<ResponsiveContainer>` inside a CSS Grid child without `min-w-0` | Grid items default to `min-width: auto`, causing `ResizeObserver` loops where the chart expands infinitely on resize. | Add `min-w-0` on every flex/grid ancestor wrapping Recharts or Visx containers. |
| Keeping stale `page=5` when user changes a facet or search query | API returns empty page 5 of a 12-row filtered result set, making valid matches appear missing. | Always reset `page: 1` atomically inside the URL filter update transaction. |

## Verification Checklist
- [ ] Horizontal scrolling keeps pinned left/right columns sharp with opaque backgrounds and zero text bleed-through.
- [ ] All numeric columns, KPI totals, percentages, and Y-axis ticks apply `tabular-nums` alignment.
- [ ] Resizing viewport narrower and wider inside CSS Grid layouts does not trigger infinite chart growth or `0px` collapse.
- [ ] Reloading or sharing the dashboard URL restores active search, facet selections, sort direction, and pagination page.
