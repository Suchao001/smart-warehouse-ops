"use client";

import {
  AlertTriangle,
  CheckCircle2,
  Pencil,
  Plus,
  Trash2,
  XCircle,
} from "lucide-react";
import type { ProductOut } from "../lib/api";

interface InventoryTableProps {
  products: ProductOut[];
  selectedProductId: number | null;
  onSelectProduct: (productId: number) => void;
  onAddProduct: () => void;
  onEditProduct: (product: ProductOut) => void;
  onRestockProduct: (productId: number, qty: number) => void;
  onDeleteProduct: (product: ProductOut) => void;
}

export function InventoryTable({
  products,
  selectedProductId,
  onSelectProduct,
  onAddProduct,
  onEditProduct,
  onRestockProduct,
  onDeleteProduct,
}: InventoryTableProps) {
  return (
    <div className="overflow-hidden rounded-lg border border-zinc-200 bg-white">
      <div className="flex items-center justify-between border-b border-zinc-200 px-4 py-3">
        <div>
          <h2 className="text-sm font-semibold text-zinc-900">
            Inventory Stock Levels
          </h2>
          <p className="text-xs text-zinc-500">
            Click a row to select for ordering, or manage SKUs directly
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs font-medium text-zinc-500 tabular-nums">
            {products.length} SKUs
          </span>
          <button
            type="button"
            onClick={onAddProduct}
            className="inline-flex items-center gap-1 rounded-md bg-zinc-900 px-2.5 py-1.5 text-xs font-medium text-white transition-colors hover:bg-zinc-800"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Product
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-zinc-200 bg-zinc-50 text-xs font-medium text-zinc-500">
              <th className="px-4 py-2.5">SKU</th>
              <th className="px-4 py-2.5">Product</th>
              <th className="px-4 py-2.5 text-right">Stock</th>
              <th className="px-4 py-2.5 text-right">Min</th>
              <th className="px-4 py-2.5 text-right">Price</th>
              <th className="px-4 py-2.5">Status</th>
              <th className="px-4 py-2.5 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-100">
            {products.map((item) => {
              const isSelected = item.id === selectedProductId;
              return (
                <tr
                  key={item.id}
                  onClick={() => onSelectProduct(item.id)}
                  className={`cursor-pointer transition-colors ${
                    isSelected ? "bg-zinc-100" : "hover:bg-zinc-50"
                  }`}
                >
                  <td className="px-4 py-2.5 font-mono text-xs font-medium text-zinc-700">
                    {item.sku}
                  </td>
                  <td className="px-4 py-2.5 font-medium text-zinc-900">
                    {item.name}
                  </td>
                  <td className="px-4 py-2.5 text-right font-semibold text-zinc-900 tabular-nums">
                    {item.stock_qty}
                  </td>
                  <td className="px-4 py-2.5 text-right text-zinc-500 tabular-nums">
                    {item.min_threshold}
                  </td>
                  <td className="px-4 py-2.5 text-right text-zinc-700 tabular-nums">
                    {item.unit_price.toLocaleString("en-US", {
                      minimumFractionDigits: 0,
                      maximumFractionDigits: 2,
                    })}
                  </td>
                  <td className="px-4 py-2.5">
                    {item.stock_qty === 0 ? (
                      <span className="inline-flex items-center gap-1 rounded-md border border-red-200 bg-red-50 px-2 py-0.5 text-xs font-medium text-red-700">
                        <XCircle className="h-3 w-3" />
                        Out of Stock
                      </span>
                    ) : item.is_low_stock ? (
                      <span className="inline-flex items-center gap-1 rounded-md border border-amber-200 bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800">
                        <AlertTriangle className="h-3 w-3" />
                        Low Stock
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700">
                        <CheckCircle2 className="h-3 w-3" />
                        Normal
                      </span>
                    )}
                  </td>
                  <td
                    className="px-4 py-2.5 text-right"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <div className="inline-flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => onRestockProduct(item.id, 10)}
                        className="rounded border border-zinc-200 bg-white px-2 py-1 font-mono text-[11px] font-medium text-zinc-700 transition-colors hover:border-zinc-900 hover:bg-zinc-900 hover:text-white"
                        title="Quick restock +10"
                      >
                        +10
                      </button>
                      <button
                        type="button"
                        onClick={() => onEditProduct(item)}
                        className="rounded p-1 text-zinc-500 transition-colors hover:bg-zinc-200 hover:text-zinc-900"
                        title="Edit product"
                        aria-label={`Edit ${item.sku}`}
                      >
                        <Pencil className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => onDeleteProduct(item)}
                        className="rounded p-1 text-zinc-500 transition-colors hover:bg-red-50 hover:text-red-700"
                        title="Delete product"
                        aria-label={`Delete ${item.sku}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
