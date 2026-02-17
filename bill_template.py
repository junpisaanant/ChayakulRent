# -*- coding: utf-8 -*-
"""
เทมเพลตบิล/ใบเสร็จ สำหรับแสดงและพิมพ์
"""
from datetime import datetime


def html_bill(
    bill_no=None,
    billing_date=None,
    tenant_name="",
    address="",
    phone="",
    room_number="",
    meter_elec=None,
    meter_water=None,
    extra_items=None,
    total=None,
    is_receipt=False,
):
    extra_items = extra_items or []
    title = "ใบเสร็จรับเงิน" if is_receipt else "ใบแจ้งหนี้/บิลห้องเช่า"
    rows = ""
    for item in extra_items:
        label = item.get("รายการ", item.get("label", "—"))
        amt = item.get("จำนวนเงิน", item.get("amount", 0))
        try:
            amt = float(amt)
        except (TypeError, ValueError):
            amt = 0
        rows += f"<tr><td>{label}</td><td style='text-align:right'>{amt:,.2f}</td></tr>"
    if not rows:
        rows = "<tr><td colspan='2'>—</td></tr>"

    meter_elec_s = f"{meter_elec:,.0f}" if meter_elec is not None else "—"
    meter_water_s = f"{meter_water:,.0f}" if meter_water is not None else "—"
    try:
        total_s = f"{float(total):,.2f}" if total is not None else "—"
    except (TypeError, ValueError):
        total_s = "—"

    html = f"""
<!DOCTYPE html>
<html lang="th">
<head>
  <meta charset="UTF-8">
  <title>{title}</title>
  <style>
    @media print {{ body {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }} }}
    body {{ font-family: 'Sarabun', 'Tahoma', sans-serif; max-width: 21cm; margin: 1cm auto; padding: 0.5cm; }}
    h1 {{ text-align: center; font-size: 1.4em; margin-bottom: 0.5em; }}
    .meta {{ margin-bottom: 1em; }}
    table {{ width: 100%; border-collapse: collapse; margin: 0.5em 0; }}
    th, td {{ border: 1px solid #333; padding: 6px 8px; text-align: left; }}
    th {{ background: #f0f0f0; }}
    .total-row {{ font-weight: bold; font-size: 1.1em; }}
    .text-right {{ text-align: right; }}
    .info {{ margin: 0.3em 0; }}
  </style>
</head>
<body>
  <h1>{title}</h1>
  <div class="meta">
    <div class="info"><strong>เลขที่:</strong> {bill_no or '—'}</div>
    <div class="info"><strong>วันที่:</strong> {billing_date or '—'}</div>
  </div>
  <div class="meta">
    <div class="info"><strong>ชื่อผู้เช่า:</strong> {tenant_name}</div>
    <div class="info"><strong>ที่อยู่:</strong> {address or '—'}</div>
    <div class="info"><strong>โทรศัพท์:</strong> {phone or '—'}</div>
    <div class="info"><strong>ห้อง:</strong> {room_number}</div>
  </div>
  <table>
    <thead>
      <tr><th>รายการ</th><th class="text-right">จำนวนเงิน (บาท)</th></tr>
    </thead>
    <tbody>
      <tr><td>มิเตอร์ไฟ</td><td class="text-right">{meter_elec_s}</td></tr>
      <tr><td>มิเตอร์น้ำ</td><td class="text-right">{meter_water_s}</td></tr>
      {rows}
      <tr class="total-row"><td>ยอดรวม</td><td class="text-right">{total_s}</td></tr>
    </tbody>
  </table>
  <p style="margin-top: 1.5em; font-size: 0.9em; color: #555;">
    สร้างเมื่อ {datetime.now().strftime("%Y-%m-%d %H:%M")}
  </p>
</body>
</html>
"""
    return html
