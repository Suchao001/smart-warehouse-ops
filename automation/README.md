# Automation (n8n Low-Stock Alert → Telegram)

โฟลเดอร์นี้เก็บ **n8n Workflow JSON** ที่รับ Webhook `low_stock_alert` จาก Backend (`POST /orders`), คำนวณ Draft PO ตามกฎ `SOP-03` (`lead_time_days > 10` → เพิ่ม Safety Stock `+20%`), และส่งข้อความแจ้งเตือนเข้า **Telegram** ทันที

## ขั้นตอนตั้งค่าให้ใช้งานได้จริง (3 ขั้น)

### 1. สร้าง Telegram Bot เพื่อเอา `Bot Token` และ `Chat ID`
1. เปิด Telegram ค้นหา **`@BotFather`** → พิมพ์ `/newbot` → ตั้งชื่อบอต → คัดลอก **`Bot Token`**
2. กดเข้าไปคุยกับบอตที่เพิ่งสร้าง แล้วกด **Start** (หรือส่งข้อความ `hi` 1 ครั้ง)
3. เปิดลิงก์นี้ในเบราว์เซอร์ (แทน `<BOT_TOKEN>` ด้วย Token ของคุณ):
   `https://api.telegram.org/bot<BOT_TOKEN>/getUpdates`
   แล้วคัดลอกตัวเลขใน `"chat": { "id": ... }` มาเป็น **`Chat ID`**

### 2. เปิด n8n และ Import Workflow
1. รัน n8n บนเครื่อง:
   ```bash
   npx n8n
   ```
   *(หรือใช้ Docker: `docker run -it --rm --name n8n -p 5678:5678 -v ~/.n8n:/home/node/.n8n n8nio/n8n`)*
2. เปิด `http://localhost:5678` → **Import from File** → เลือก `automation/n8n_low_stock_workflow.json`
3. คลิกที่ Node **`Send Telegram Alert`**:
   - สร้าง **Telegram API Credential** แล้ววาง **`Bot Token`**
   - เปลี่ยนช่อง `Chat ID` จาก `YOUR_TELEGRAM_CHAT_ID` เป็นตัวเลข **`Chat ID`** ของคุณ
4. กด **Save** และเปิดสวิตช์ **Active** (มุมขวาบน)

### 3. ทดสอบยิงจริง (2 วิธี)
- **วิธี A (ยิงตรงเข้า n8n ด้วย `curl`):**
  ```bash
  curl -X POST http://localhost:5678/webhook/low-stock \
    -H "Content-Type: application/json" \
    -d '{"event":"low_stock_alert","sku":"SKU-001","product_name":"Wireless Barcode Scanner","current_qty":9,"min_threshold":10,"supplier_email":"orders@apex-supply.example","lead_time_days":12}'
  ```
- **วิธี B (ทดสอบครบวงจรจากหน้าเว็บ `http://localhost:3000`):**
  1. ตรวจว่าใน `backend/.env` มีบรรทัดนี้:
     `N8N_LOW_STOCK_WEBHOOK_URL=http://localhost:5678/webhook/low-stock`
  2. รัน FastAPI (`8000`) และ Next.js (`3000`) แล้วลองสั่ง `SKU-001` จำนวน `6` ชิ้น (`15 -> 9 < 10`) → แจ้งเตือนจะเด้งเข้า Telegram ทันที
