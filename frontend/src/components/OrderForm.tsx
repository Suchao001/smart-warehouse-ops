"use client";

import { useState } from "react";
import { AlertCircle, BellRing, CheckCircle2, PackagePlus } from "lucide-react";
import { createOrder, type OrderOut, type ProductOut } from "../lib/api";

interface OrderFormProps {
  products: ProductOut[];
  selectedProductId: number | null;
  onSelectProduct: (productId: number) => void;
  onOrderCreated: () => Promise<void>;
}

export function OrderForm({
  products,
  selectedProductId,
  onSelectProduct,
  onOrderCreated,
}: OrderFormProps) {
  const [customerName, setCustomerName] = useState("บริษัท ตัวอย่าง จำกัด");
  const [qty, setQty] = useState(1);
  const [submitting, setSubmitting] = useState(false);
  const [lastOrder, setLastOrder] = useState<OrderOut | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const activeProductId = selectedProductId ?? products[0]?.id ?? 1;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg(null);
    setLastOrder(null);

    try {
      const order = await createOrder({
        customer_name: customerName.trim(),
        product_id: activeProductId,
        qty,
      });
      setLastOrder(order);
      await onOrderCreated();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to create order");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="rounded-lg border border-zinc-200 bg-white p-4">
      <div className="mb-3 flex items-center gap-2">
        <PackagePlus className="h-4 w-4 text-zinc-700" />
        <h2 className="text-sm font-semibold text-zinc-900">
          Create Order (Atomic Stock Check)
        </h2>
      </div>

      <form onSubmit={handleSubmit} className="grid gap-3 sm:grid-cols-4">
        <div className="sm:col-span-2">
          <label className="mb-1 block text-xs font-medium text-zinc-600">
            Product
          </label>
          <select
            value={activeProductId}
            onChange={(e) => onSelectProduct(Number(e.target.value))}
            className="w-full rounded-md border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-zinc-900 focus:outline-none"
          >
            {products.map((p) => (
              <option key={p.id} value={p.id}>
                {p.sku} — {p.name} (Stock: {p.stock_qty})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600">
            Customer
          </label>
          <input
            type="text"
            required
            value={customerName}
            onChange={(e) => setCustomerName(e.target.value)}
            className="w-full rounded-md border border-zinc-300 px-3 py-2 text-sm text-zinc-900 focus:border-zinc-900 focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-zinc-600">
            Qty
          </label>
          <div className="flex gap-2">
            <input
              type="number"
              min={1}
              required
              value={qty}
              onChange={(e) => setQty(Math.max(1, Number(e.target.value)))}
              className="w-full rounded-md border border-zinc-300 px-3 py-2 text-sm text-zinc-900 tabular-nums focus:border-zinc-900 focus:outline-none"
            />
            <button
              type="submit"
              disabled={submitting || products.length === 0}
              className="shrink-0 rounded-md bg-zinc-900 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-800 disabled:opacity-50"
            >
              {submitting ? "Saving..." : "Submit"}
            </button>
          </div>
        </div>
      </form>

      {errorMsg && (
        <div className="mt-3 flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>Order rejected: {errorMsg}</span>
        </div>
      )}

      {lastOrder && (
        <div className="mt-3 space-y-2">
          <div className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>
              Order #{lastOrder.id} confirmed ({lastOrder.qty} units for{" "}
              {lastOrder.customer_name})
            </span>
          </div>

          {lastOrder.low_stock_triggered && (
            <div className="flex items-center gap-2 rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
              <BellRing className="h-4 w-4 shrink-0" />
              <span>
                Low stock threshold reached — outbound webhook queued for n8n
                Draft PO.
              </span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
