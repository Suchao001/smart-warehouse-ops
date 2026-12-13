# Automation (n8n Low-Stock Workflow)

โฟลเดอร์นี้เก็บ **n8n Workflow JSON** ที่รับ Webhook `low_stock_alert` จาก Backend (`POST /orders`) เพื่อคำนวณ Draft Purchase Order ตามกติกาใน `SOP-03` (`lead_time_days > 10` → เพิ่ม Safety Stock `+20%`)

## วิธีใช้งานใน n8n
1. เปิด n8n → **Import from File** → เลือก `automation/n8n_low_stock_workflow.json`
2. เปิดใช้งาน (Activate) Workflow เพื่อรับ request ที่ `http://localhost:5678/webhook/low-stock`
3. ทดสอบยิงตรงด้วย `curl`:
```bash
curl -X POST http://localhost:5678/webhook/low-stock \
  -H "Content-Type: application/json" \
  -d '{"event":"low_stock_alert","sku":"SKU-001","product_name":"Wireless Barcode Scanner","current_qty":9,"min_threshold":10,"supplier_email":"orders@apex-supply.example","lead_time_days":12}'
```
