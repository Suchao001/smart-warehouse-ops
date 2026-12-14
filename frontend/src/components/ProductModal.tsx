"use client";

import { useEffect, useState } from "react";
import { AlertCircle, X } from "lucide-react";
import {
  createProduct,
  updateProduct,
  type ProductOut,
  type SupplierOut,
} from "../lib/api";

interface ProductModalProps {
  open: boolean;
  editingProduct: ProductOut | null;
  suppliers: SupplierOut[];
  onClose: () => void;
  onSaved: () => Promise<void>;
}

export function ProductModal({
  open,
  editingProduct,
  suppliers,
  onClose,
  onSaved,
}: ProductModalProps) {
  const [sku, setSku] = useState("");
  const [name, setName] = useState("");
  const [stockQty, setStockQty] = useState(10);
  const [minThreshold, setMinThreshold] = useState(5);
  const [unitPrice, setUnitPrice] = useState(100);
  const [supplierId, setSupplierId] = useState(1);
  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setErrorMsg(null);
    if (editingProduct) {
      setSku(editingProduct.sku);
      setName(editingProduct.name);
      setStockQty(editingProduct.stock_qty);
      setMinThreshold(editingProduct.min_threshold);
      setUnitPrice(editingProduct.unit_price);
      setSupplierId(editingProduct.supplier_id);
    } else {
      setSku("");
      setName("");
      setStockQty(10);
      setMinThreshold(5);
      setUnitPrice(100);
      setSupplierId(suppliers[0]?.id ?? 1);
    }
  }, [open, editingProduct, suppliers]);

  if (!open) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setErrorMsg(null);
    try {
      if (editingProduct) {
        await updateProduct(editingProduct.id, {
          name: name.trim(),
          stock_qty: stockQty,
          min_threshold: minThreshold,
          unit_price: unitPrice,
        });
      } else {
        await createProduct({
          sku: sku.trim(),
          name: name.trim(),
          stock_qty: stockQty,
          min_threshold: minThreshold,
          unit_price: unitPrice,
          supplier_id: supplierId,
        });
      }
      await onSaved();
      onClose();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to save product");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-zinc-900/35 p-4">
      <div className="w-full max-w-md rounded-lg border border-zinc-200 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-zinc-200 px-5 py-3.5">
          <h2 className="text-sm font-semibold text-zinc-900">
            {editingProduct ? `Edit Product (${editingProduct.sku})` : "Add New Product"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1 text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900"
            aria-label="Close modal"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3 p-5">
          {!editingProduct && (
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-600">
                SKU Code
              </label>
              <input
                type="text"
                required
                placeholder="e.g. SKU-010"
                value={sku}
                onChange={(e) => setSku(e.target.value)}
                className="w-full rounded-md border border-zinc-300 px-3 py-2 font-mono text-sm text-zinc-900 focus:border-zinc-900 focus:outline-none"
              />
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-medium text-zinc-600">
              Product Name
            </label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full rounded-md border border-zinc-300 px-3 py-2 text-sm text-zinc-900 focus:border-zinc-900 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-600">
                Stock Qty
              </label>
              <input
                type="number"
                min={0}
                required
                value={stockQty}
                onChange={(e) => setStockQty(Math.max(0, Number(e.target.value)))}
                className="w-full rounded-md border border-zinc-300 px-3 py-2 text-sm tabular-nums text-zinc-900 focus:border-zinc-900 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-600">
                Min Alert
              </label>
              <input
                type="number"
                min={0}
                required
                value={minThreshold}
                onChange={(e) => setMinThreshold(Math.max(0, Number(e.target.value)))}
                className="w-full rounded-md border border-zinc-300 px-3 py-2 text-sm tabular-nums text-zinc-900 focus:border-zinc-900 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-600">
                Price (THB)
              </label>
              <input
                type="number"
                min={0}
                step="0.01"
                required
                value={unitPrice}
                onChange={(e) => setUnitPrice(Math.max(0, Number(e.target.value)))}
                className="w-full rounded-md border border-zinc-300 px-3 py-2 text-sm tabular-nums text-zinc-900 focus:border-zinc-900 focus:outline-none"
              />
            </div>
          </div>

          {!editingProduct && (
            <div>
              <label className="mb-1 block text-xs font-medium text-zinc-600">
                Supplier
              </label>
              <select
                value={supplierId}
                onChange={(e) => setSupplierId(Number(e.target.value))}
                className="w-full rounded-md border border-zinc-300 bg-white px-3 py-2 text-sm text-zinc-900 focus:border-zinc-900 focus:outline-none"
              >
                {suppliers.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name} (Lead time: {s.lead_time_days}d)
                  </option>
                ))}
              </select>
            </div>
          )}

          {errorMsg && (
            <div className="flex items-center gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-zinc-200 px-3.5 py-2 text-xs font-medium text-zinc-700 hover:bg-zinc-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-md bg-zinc-900 px-4 py-2 text-xs font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
            >
              {saving ? "Saving..." : editingProduct ? "Save Changes" : "Create SKU"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
