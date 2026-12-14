"use client";

import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import type { ProductOut } from "../lib/api";

interface InventoryTableProps {
  products: ProductOut[];
  selectedProductId: number | null;
  onSelectProduct: (productId: number) => void;
}

export function InventoryTable({
  products,
  selectedProductId,
  onSelectProduct,
}: InventoryTableProps) {
  return (
    <div className="overflow-hidden rounded-lg border border-zinc-200 bg-white">
      <div className="flex items-center justify-between border-b border-zinc-200 px-4 py-3">
        <div>
          <h2 className="text-sm font-semibold text-zinc-900">
            Inventory Stock Levels
          </h2>
          <p className="text-xs text-zinc-500">
            Click a row to pre-fill the order form
          </p>
        </div>
        <span className="text-xs font-medium text-zinc-500 tabular-nums">
          {products.length} SKUs
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-zinc-200 bg-zinc-50 text-xs font-medium text-zinc-500">
              <th className="px-4 py-2.5">SKU</th>
              <th className="px-4 py-2.5">Product</th>
              <th className="px-4 py-2.5 text-right">Stock</th>
              <th className="px-4 py-2.5 text-right">Min</th>
              <th className="px-4 py-2.5 text-right">Price (THB)</th>
              <th className="px-4 py-2.5">Status</th>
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
                      minimumFractionDigits: 2,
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
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
