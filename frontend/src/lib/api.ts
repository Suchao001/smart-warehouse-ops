export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export interface ProductOut {
  id: number;
  sku: string;
  name: string;
  stock_qty: number;
  min_threshold: number;
  unit_price: number;
  supplier_id: number;
  is_low_stock: boolean;
}

export interface SupplierOut {
  id: number;
  name: string;
  contact_email: string | null;
  lead_time_days: number;
}

export interface ProductCreate {
  sku: string;
  name: string;
  stock_qty: number;
  min_threshold: number;
  unit_price: number;
  supplier_id: number;
}

export interface ProductUpdate {
  name?: string;
  stock_qty?: number;
  min_threshold?: number;
  unit_price?: number;
}

export interface OrderCreate {
  customer_name: string;
  product_id: number;
  qty: number;
}

export interface OrderOut {
  id: number;
  customer_name: string;
  product_id: number;
  qty: number;
  status: string;
  created_at: string;
  low_stock_triggered: boolean;
}

export interface AgentAskResponse {
  answer: string;
  tool_used: string | null;
  citations: string[];
  latency_ms: number;
}

export interface SopDocOut {
  filename: string;
  title: string;
  content: string;
}

async function parseErrorDetail(res: Response): Promise<string> {
  try {
    const body = (await res.json()) as { detail?: string };
    if (body?.detail) return body.detail;
  } catch {
    // Ignore non-JSON bodies
  }
  return `Request failed with status ${res.status}`;
}

export async function fetchProducts(): Promise<ProductOut[]> {
  const res = await fetch(`${API_BASE_URL}/products`, { cache: "no-store" });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return (await res.json()) as ProductOut[];
}

export async function fetchSuppliers(): Promise<SupplierOut[]> {
  const res = await fetch(`${API_BASE_URL}/suppliers`, { cache: "no-store" });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return (await res.json()) as SupplierOut[];
}

export async function createProduct(payload: ProductCreate): Promise<ProductOut> {
  const res = await fetch(`${API_BASE_URL}/products`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return (await res.json()) as ProductOut;
}

export async function updateProduct(
  productId: number,
  payload: ProductUpdate
): Promise<ProductOut> {
  const res = await fetch(`${API_BASE_URL}/products/${productId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return (await res.json()) as ProductOut;
}

export async function restockProduct(
  productId: number,
  qty: number
): Promise<ProductOut> {
  const res = await fetch(`${API_BASE_URL}/products/${productId}/restock`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ qty }),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return (await res.json()) as ProductOut;
}

export async function deleteProduct(productId: number): Promise<void> {
  const res = await fetch(`${API_BASE_URL}/products/${productId}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
}

export async function createOrder(payload: OrderCreate): Promise<OrderOut> {
  const res = await fetch(`${API_BASE_URL}/orders`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return (await res.json()) as OrderOut;
}

export async function askCopilot(question: string): Promise<AgentAskResponse> {
  const res = await fetch(`${API_BASE_URL}/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return (await res.json()) as AgentAskResponse;
}

export async function fetchSops(): Promise<SopDocOut[]> {
  const res = await fetch(`${API_BASE_URL}/sops`, { cache: "no-store" });
  if (!res.ok) throw new Error(await parseErrorDetail(res));
  return (await res.json()) as SopDocOut[];
}
