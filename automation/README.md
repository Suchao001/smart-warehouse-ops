# Automation (Phase 2)

โฟลเดอร์นี้สำหรับเก็บ **n8n Workflow JSON** ที่รับ Webhook `low_stock_alert` จาก Backend แล้วดำเนินการ:
1. แจ้งเตือนเข้า Slack / Discord / Email
2. สร้าง Draft Purchase Order ส่งให้ Supplier ตาม `lead_time_days` และเงื่อนไขใน `SOP-03`
