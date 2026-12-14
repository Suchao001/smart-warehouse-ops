"use client";

import { useCallback, useEffect, useState } from "react";
import { BookOpen, Boxes, RefreshCw } from "lucide-react";
import { CopilotPanel } from "../components/CopilotPanel";
import { InventoryTable } from "../components/InventoryTable";
import { OrderForm } from "../components/OrderForm";
import { ProductModal } from "../components/ProductModal";
import { SopDrawer } from "../components/SopDrawer";
import {
  deleteProduct,
  fetchProducts,
  fetchSuppliers,
  restockProduct,
  type ProductOut,
  type SupplierOut,
} from "../lib/api";

export default function HomePage() {
  const [products, setProducts] = useState<ProductOut[]>([]);
  const [suppliers, setSuppliers] = useState<SupplierOut[]>([]);
  const [selectedProductId, setSelectedProductId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [apiError, setApiError] = useState<string | null>(null);
  const [actionNotice, setActionNotice] = useState<string | null>(null);
  const [sopDrawerOpen, setSopDrawerOpen] = useState(false);
  const [sopFilename, setSopFilename] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState<ProductOut | null>(null);

  function handleOpenSop(filename: string | null) {
    setSopFilename(filename);
    setSopDrawerOpen(true);
  }

  const loadData = useCallback(async () => {
    setLoading(true);
    setApiError(null);
    try {
      const [prodData, supData] = await Promise.all([
        fetchProducts(),
        fetchSuppliers(),
      ]);
      setProducts(prodData);
      setSuppliers(supData);
      setSelectedProductId((prev) =>
        prev && prodData.some((p) => p.id === prev) ? prev : prodData[0]?.id ?? null
      );
    } catch (err) {
      setApiError(
        err instanceof Error
          ? err.message
          : "Cannot connect to FastAPI backend at http://127.0.0.1:8000"
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
    const params = new URLSearchParams(window.location.search);
    const sopParam = params.get("sop");
    if (sopParam) {
      setSopFilename(sopParam);
      setSopDrawerOpen(true);
    }
  }, [loadData]);

  async function handleRestock(productId: number, qty: number) {
    setActionNotice(null);
    setApiError(null);
    try {
      const updated = await restockProduct(productId, qty);
      setActionNotice(`Restocked ${updated.sku} (+${qty}) -> ${updated.stock_qty} units`);
      await loadData();
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Failed to restock product");
    }
  }

  async function handleDelete(product: ProductOut) {
    if (!window.confirm(`Delete ${product.sku} (${product.name})?`)) return;
    setActionNotice(null);
    setApiError(null);
    try {
      await deleteProduct(product.id);
      setActionNotice(`Deleted ${product.sku}`);
      await loadData();
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Failed to delete product");
    }
  }

  const lowStockCount = products.filter((p) => p.is_low_stock).length;
  const totalUnits = products.reduce((sum, p) => sum + p.stock_qty, 0);

  return (
    <div className="min-h-screen bg-zinc-50 text-zinc-900">
      <header className="border-b border-zinc-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-zinc-900 text-white">
              <Boxes className="h-4 w-4" />
            </div>
            <div>
              <h1 className="text-sm font-semibold text-zinc-900">
                Smart Warehouse &amp; Order Ops
              </h1>
              <p className="text-xs text-zinc-500">
                Inventory CRUD, Atomic Orders &amp; AI Copilot Workbench
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => handleOpenSop(null)}
              className="inline-flex items-center gap-1.5 rounded-md border border-zinc-200 bg-white px-3 py-1.5 text-xs font-medium text-zinc-700 transition-colors hover:bg-zinc-50"
            >
              <BookOpen className="h-3.5 w-3.5" />
              SOP Docs
            </button>

            <button
              type="button"
              onClick={() => void loadData()}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-md border border-zinc-200 bg-white px-3 py-1.5 text-xs font-medium text-zinc-700 transition-colors hover:bg-zinc-50 disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {apiError && (
          <div className="mb-4 rounded-md border border-red-200 bg-red-50 px-4 py-2.5 text-xs text-red-700">
            {apiError}
          </div>
        )}
        {actionNotice && (
          <div className="mb-4 rounded-md border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs text-emerald-800">
            {actionNotice}
          </div>
        )}

        <div className="mb-6 grid gap-4 sm:grid-cols-3">
          <div className="rounded-lg border border-zinc-200 bg-white p-4">
            <p className="text-xs font-medium text-zinc-500">Total SKUs</p>
            <p className="mt-1 text-2xl font-semibold text-zinc-900 tabular-nums">
              {products.length}
            </p>
          </div>
          <div className="rounded-lg border border-zinc-200 bg-white p-4">
            <p className="text-xs font-medium text-zinc-500">Low / Out of Stock</p>
            <p className="mt-1 text-2xl font-semibold text-amber-700 tabular-nums">
              {lowStockCount}
            </p>
          </div>
          <div className="rounded-lg border border-zinc-200 bg-white p-4">
            <p className="text-xs font-medium text-zinc-500">Total Units in Stock</p>
            <p className="mt-1 text-2xl font-semibold text-zinc-900 tabular-nums">
              {totalUnits}
            </p>
          </div>
        </div>

        <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-7">
            <InventoryTable
              products={products}
              selectedProductId={selectedProductId}
              onSelectProduct={setSelectedProductId}
              onAddProduct={() => {
                setEditingProduct(null);
                setModalOpen(true);
              }}
              onEditProduct={(product) => {
                setEditingProduct(product);
                setModalOpen(true);
              }}
              onRestockProduct={(id, qty) => void handleRestock(id, qty)}
              onDeleteProduct={(product) => void handleDelete(product)}
            />
            <OrderForm
              products={products}
              selectedProductId={selectedProductId}
              onSelectProduct={setSelectedProductId}
              onOrderCreated={loadData}
            />
          </div>

          <div className="lg:col-span-5">
            <CopilotPanel onOpenSop={(file) => handleOpenSop(file)} />
          </div>
        </div>
      </main>

      <SopDrawer
        open={sopDrawerOpen}
        initialFilename={sopFilename}
        onClose={() => setSopDrawerOpen(false)}
      />

      <ProductModal
        open={modalOpen}
        editingProduct={editingProduct}
        suppliers={suppliers}
        onClose={() => setModalOpen(false)}
        onSaved={loadData}
      />
    </div>
  );
}
