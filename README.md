# Smart Warehouse & Order Ops Copilot

Mini-project จำลองระบบหลังบ้าน **Warehouse & Sales Operations** (ERP ขนาดย่อม) ที่รวม **Full-Stack + Workflow Automation + RAG & Evaluation + AI Agent** เพื่อฝึกปฏิบัติและใช้ Pitch ทักษะระดับ Production

## Business Problem
ทีมคลังสินค้าและฝ่ายขายต้องสลับหน้าจอไปมาระหว่างระบบสต็อก, ใบสั่งซื้อ และเอกสารคู่มือ (SOP) รวมถึงมักรู้ตัวช้าเมื่อสินค้าใกล้หมด

## System Architecture

```mermaid
flowchart LR
    U[User / Ops Staff] --> FE[Frontend: Next.js + TS]
    FE --> API[Backend: FastAPI]
    API --> DB[(SQLite / Postgres)]
    API -->|stock < min_threshold| WH[Webhook]
    WH --> N8N[n8n Automation: Alert & Draft PO]
    API --> AG[AI Ops Agent]
    AG -->|Policy / SOP| RAG[Hybrid RAG + Reranker]
    AG -->|Stock / Order| API
    RAG --> PHX[Arize Phoenix Tracing & RAGAS Eval]
```

## Project Structure

```text
smart-warehouse-ops/
├── AGENTS.md          # กติกาและบริบทสำหรับ AI Coding Agents (Claude Code, Cursor, Antigravity)
├── README.md          # ภาพรวมโปรเจกต์
├── wiki/              # LLM Wiki: คลังความรู้โปรเจกต์ที่ AI Agent ช่วยอัปเดตตลอดการพัฒนา
├── data/
│   ├── sop/           # เอกสาร SOP คลังสินค้าจำลอง (ใช้ทำ RAG)
│   └── eval/          # Golden Test Set (eval_set.json) สำหรับวัดผล RAG
├── backend/           # Phase 1: FastAPI + SQLite + RAG + Eval
├── automation/        # Phase 2: n8n Webhook Workflows
└── frontend/          # Phase 3: React / Next.js + TypeScript Dashboard
```

## Roadmap (ทำทีละเฟส)
- **Phase 1 (Core Backend + RAG + Eval):** DB 3 ตาราง, REST API, Hybrid RAG บน `data/sop/`, วัดผลด้วย RAGAS + Arize Phoenix
- **Phase 2 (Automation & Agent):** Tool-calling Agent (แยก RAG vs API) + Webhook → n8n แจ้งเตือนสต็อกต่ำ
- **Phase 3 (Frontend):** Dashboard ดูสต็อก/ออเดอร์ + ช่องแชท Ops Copilot
