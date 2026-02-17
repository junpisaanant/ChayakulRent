# -*- coding: utf-8 -*-
"""
หน้าจอจัดการผู้เช่า: ตาราง, ค้นหา, เพิ่ม/แก้ไข/ลบ, เลือกห้อง (ว่างเท่านั้น), รายละเอียดผู้เช่า + ประวัติ + บิล + กราฟน้ำ/ไฟ
"""
import streamlit as st
from datetime import date
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import notion_db as db
from bill_template import html_bill

st.set_page_config(page_title="ผู้เช่า", page_icon="👤", layout="wide")

def ensure_session():
    if "tenant_view_id" not in st.session_state:
        st.session_state.tenant_view_id = None
    if "tenant_add_new" not in st.session_state:
        st.session_state.tenant_add_new = False
    if "tenant_edit_id" not in st.session_state:
        st.session_state.tenant_edit_id = None
    if "tenant_confirm_delete" not in st.session_state:
        st.session_state.tenant_confirm_delete = None
    if "tenant_create_bill_id" not in st.session_state:
        st.session_state.tenant_create_bill_id = None
    if "tenant_created_bill_id" not in st.session_state:
        st.session_state.tenant_created_bill_id = None

ensure_session()

st.markdown("# 👤 จัดการผู้เช่า")

try:
    tenants = db.tenants_list()
except Exception as e:
    st.error(f"ไม่สามารถโหลดข้อมูลจาก Notion ได้: {e}")
    st.stop()

# ค้นหา
search = st.text_input("🔍 ค้นหาผู้เช่า (ชื่อ)", placeholder="พิมพ์เพื่อกรอง...")
if search:
    search = search.strip().lower()
    tenants = [t for t in tenants if search in (t.get("ชื่อ") or "").lower()]

# ปุ่มเพิ่มผู้เช่า
if st.button("➕ เพิ่มผู้เช่ารายใหม่"):
    st.session_state.tenant_add_new = True
    st.session_state.tenant_view_id = None

# --- ฟอร์มเพิ่มผู้เช่าใหม่ + เลือกห้อง ---
if st.session_state.tenant_add_new:
    st.markdown("---")
    st.subheader("➕ เพิ่มผู้เช่ารายใหม่")
    with st.form("form_new_tenant"):
        name = st.text_input("ชื่อ *")
        id_card = st.number_input("เลขบัตรประชาชน", min_value=0, value=0, step=1, format="%d")
        email = st.text_input("Email")
        line_id = st.text_input("Line ID")
        phone = st.text_input("Phone")
        address = st.text_area("ที่อยู่")
        birth = st.date_input("วันเกิด", value=None)
        id_expiry = st.date_input("วันหมดอายุบัตร", value=None)
        status = st.selectbox("สถานะการเช่า", ["ว่าง", "เช่าอยู่", "อื่นๆ"], index=0)
        submitted = st.form_submit_button("บันทึกผู้เช่า")
        if submitted and name.strip():
            try:
                tenant_id = db.tenant_create({
                    "ชื่อ": name.strip(),
                    "เลขบัตรประชาชน": id_card if id_card else None,
                    "Email": email or None,
                    "Line ID": line_id or None,
                    "Phone": phone or None,
                    "ที่อยู่": address or None,
                    "วันเกิด": birth.strftime("%Y-%m-%d") if birth else None,
                    "วันหมดอายุบัตร": id_expiry.strftime("%Y-%m-%d") if id_expiry else None,
                    "สถานะการเช่า": status,
                })
                st.success("เพิ่มผู้เช่าเรียบร้อย")
                st.session_state.tenant_add_new = False
                st.session_state.tenant_view_id = tenant_id
                st.rerun()
            except Exception as e:
                st.error(str(e))
        elif submitted:
            st.warning("กรุณากรอกชื่อ")
    st.info("หลังบันทึกผู้เช่าแล้ว ให้กดดูที่รายการผู้เช่านั้น เพื่อเลือกห้องว่างและสร้างรายการเช่าได้")
    if st.button("ยกเลิก"):
        st.session_state.tenant_add_new = False
        st.rerun()

# --- ตารางผู้เช่า ---
if not st.session_state.tenant_add_new:
    st.markdown("---")
    st.markdown("#### รายการผู้เช่าทั้งหมด (เรียงตามชื่อ)")
    if not tenants:
        st.info("ยังไม่มีผู้เช่า")
    else:
        df = pd.DataFrame([{
            "ชื่อ": t.get("ชื่อ") or "—",
            "โทรศัพท์": t.get("Phone") or "—",
            "อีเมล": t.get("Email") or "—",
            "สถานะ": t.get("สถานะการเช่า") or "—",
        } for t in tenants])
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown("เลือกผู้เช่าเพื่อดูหรือออกบิล:")
        n_cols = 4
        for start in range(0, len(tenants), n_cols):
            cols = st.columns(n_cols)
            for j in range(n_cols):
                idx = start + j
                if idx >= len(tenants):
                    break
                t = tenants[idx]
                with cols[j]:
                    st.caption(t.get("ชื่อ") or "—")
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("ดู", key=f"view_{t['id']}"):
                            st.session_state.tenant_view_id = t["id"]
                            st.rerun()
                    with c2:
                        if st.button("ออกบิล", key=f"bill_{t['id']}"):
                            st.session_state.tenant_create_bill_id = t["id"]
                            st.session_state.tenant_view_id = t["id"]
                            st.rerun()

# --- หน้ารายละเอียดผู้เช่า ---
if st.session_state.tenant_view_id and not st.session_state.tenant_add_new:
    tenant_id = st.session_state.tenant_view_id
    tenant = db.tenant_get(tenant_id)
    if not tenant:
        st.warning("ไม่พบผู้เช่า")
        st.session_state.tenant_view_id = None
        st.rerun()

    st.markdown("---")
    st.subheader(f"👤 {tenant.get('ชื่อ')}")

    if st.button("← กลับรายการ"):
        st.session_state.tenant_view_id = None
        st.session_state.tenant_edit_id = None
        st.session_state.tenant_create_bill_id = None
        st.session_state.tenant_created_bill_id = None
        st.rerun()

    if st.button("✏️ แก้ไขข้อมูล"):
        st.session_state.tenant_edit_id = tenant_id

    if st.session_state.get("tenant_confirm_delete") == tenant_id:
        if st.button("ยืนยันลบผู้เช่า?"):
            try:
                db.tenant_delete(tenant_id)
                st.success("ลบแล้ว")
                st.session_state.tenant_view_id = None
                st.session_state.tenant_confirm_delete = None
                st.rerun()
            except Exception as e:
                st.error(str(e))
        if st.button("ไม่ลบ"):
            st.session_state.tenant_confirm_delete = None
            st.rerun()
    else:
        if st.button("🗑️ ลบ"):
            st.session_state.tenant_confirm_delete = tenant_id
            st.rerun()

    # แก้ไข
    if st.session_state.get("tenant_edit_id") == tenant_id:
        with st.form("form_edit_tenant"):
            name = st.text_input("ชื่อ", value=tenant.get("ชื่อ") or "")
            id_card = st.number_input("เลขบัตรประชาชน", value=tenant.get("เลขบัตรประชาชน") or 0, min_value=0, format="%d")
            email = st.text_input("Email", value=tenant.get("Email") or "")
            line_id = st.text_input("Line ID", value=tenant.get("Line ID") or "")
            phone = st.text_input("Phone", value=tenant.get("Phone") or "")
            address = st.text_area("ที่อยู่", value=tenant.get("ที่อยู่") or "")
            birth = st.text_input("วันเกิด (YYYY-MM-DD)", value=tenant.get("วันเกิด") or "")
            id_expiry = st.text_input("วันหมดอายุบัตร (YYYY-MM-DD)", value=tenant.get("วันหมดอายุบัตร") or "")
            status_options = ["ว่าง", "เช่าอยู่", "อื่นๆ"]
            current_status = tenant.get("สถานะการเช่า") or ""
            status_idx = status_options.index(current_status) if current_status in status_options else 0
            status = st.selectbox("สถานะการเช่า", status_options, index=status_idx)
            if st.form_submit_button("บันทึก"):
                try:
                    db.tenant_update(tenant_id, {
                        "ชื่อ": name,
                        "เลขบัตรประชาชน": id_card if id_card else None,
                        "Email": email or None,
                        "Line ID": line_id,
                        "Phone": phone or None,
                        "ที่อยู่": address,
                        "วันเกิด": birth if birth else None,
                        "วันหมดอายุบัตร": id_expiry if id_expiry else None,
                        "สถานะการเช่า": status or None,
                    })
                    st.success("แก้ไขแล้ว")
                    st.session_state.tenant_edit_id = None
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
            if st.form_submit_button("ยกเลิก"):
                st.session_state.tenant_edit_id = None
                st.rerun()

    # ข้อมูลผู้เช่า
    st.markdown("**ข้อมูลผู้เช่า**")
    st.write("โทร:", tenant.get("Phone") or "—", " | อีเมล:", tenant.get("Email") or "—", " | Line:", tenant.get("Line ID") or "—")
    st.write("ที่อยู่:", tenant.get("ที่อยู่") or "—")
    st.write("วันเกิด:", tenant.get("วันเกิด") or "—", " | หมดอายุบัตร:", tenant.get("วันหมดอายุบัตร") or "—", " | สถานะ:", tenant.get("สถานะการเช่า") or "—")

    # ประวัติการเช่าห้อง
    st.markdown("#### 📋 ประวัติการเช่าห้อง")
    rentals = db.get_rentals_for_tenant(tenant_id, sort_by_start=True)
    if not rentals:
        st.info("ยังไม่มีประวัติการเช่า")
    else:
        for r in rentals:
            start = r.get("วันที่เริ่มเช่า") or "—"
            end = r.get("วันที่สิ้นสุดการเช่า") or "เช่าอยู่"
            room_ids = r.get("ห้องเช่า_ids") or []
            room_name = "—"
            if room_ids:
                room = db.room_get(room_ids[0])
                room_name = room.get("หมายเลขห้อง") if room else "—"
            st.write(f"- {start} → {end} — ห้อง {room_name}")

    # เพิ่มการเช่า (เลือกห้องว่าง)
    st.markdown("#### เพิ่มการเช่า (เลือกห้องว่าง)")
    available_room_ids = db.get_available_room_ids()
    rooms = db.rooms_list()
    room_options = {r["id"]: f"{r.get('หมายเลขห้อง')} — {r.get('สถานที่') or '-'}" for r in rooms if r["id"] in available_room_ids}
    if room_options:
        selected_room_id = st.selectbox("ห้อง", options=list(room_options.keys()), format_func=lambda x: room_options.get(x, x), key="tenant_select_room")
        start_date = st.date_input("วันที่เริ่มเช่า", value=date.today(), key="tenant_start")
        end_date = st.date_input("วันที่สิ้นสุด (ไม่บังคับ)", value=None, key="tenant_end")
        if st.button("สร้างรายการเช่า"):
            try:
                db.rental_create(tenant_id, selected_room_id, start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d") if end_date else None)
                st.success("สร้างรายการเช่าแล้ว")
                st.rerun()
            except Exception as e:
                st.error(str(e))
    else:
        st.info("ไม่มีห้องว่าง")

    # บิลห้องเช่าทั้งหมด
    st.markdown("#### 📄 บิลห้องเช่าทั้งหมด")
    bills = db.get_bills_for_tenant(tenant_id)
    if not bills:
        st.info("ยังไม่มีบิล")
    else:
        for b in bills:
            st.write(f"- {b.get('Name')} | {b.get('วันที่เรียกเก็บเงิน')} | มิเตอร์ไฟ: {b.get('มิเตอร์ไฟ')} น้ำ: {b.get('มิเตอร์น้ำ')} | ยอด: {b.get('ยอดเรียกเก็บ')} | {b.get('สถานะ')}")

    # กราฟสถิติน้ำและไฟ (กราฟแท่ง)
    st.markdown("#### 📊 สถิติการใช้น้ำและไฟ")
    if not bills:
        st.info("ไม่มีข้อมูลบิลสำหรับแสดงกราฟ")
    else:
        labels = [b.get("Name") or b.get("วันที่เรียกเก็บเงิน") or "บิล" for b in bills]
        elec = [b.get("มิเตอร์ไฟ") or 0 for b in bills]
        water = [b.get("มิเตอร์น้ำ") or 0 for b in bills]
        fig = go.Figure(data=[
            go.Bar(name="มิเตอร์ไฟ", x=labels, y=elec, marker_color="gold"),
            go.Bar(name="มิเตอร์น้ำ", x=labels, y=water, marker_color="lightblue"),
        ])
        fig.update_layout(barmode="group", title="มิเตอร์ไฟ / มิเตอร์น้ำ ต่อบิล", xaxis_title="บิล", yaxis_title="หน่วย")
        st.plotly_chart(fig, use_container_width=True)

    # --- ออกบิลจากหน้านี้ ---
    if st.session_state.tenant_create_bill_id == tenant_id:
        st.markdown("---")
        st.markdown("#### 📄 ออกบิล")
        active_rentals = [r for r in rentals if not r.get("วันที่สิ้นสุดการเช่า") or r.get("วันที่สิ้นสุดการเช่า") >= str(date.today())]
        if not active_rentals:
            st.warning("ผู้เช่าคนนี้ไม่มีรายการเช่าที่กำลังดำเนินอยู่")
            st.session_state.tenant_create_bill_id = None
        else:
            rental = active_rentals[0]
            room_id = (rental.get("ห้องเช่า_ids") or [None])[0]
            room = db.room_get(room_id) if room_id else {}
            billing_date = st.date_input("วันที่เรียกเก็บเงิน", value=date.today(), key="tb_date").strftime("%Y-%m-%d")
            meter_elec = st.number_input("มิเตอร์ไฟ", min_value=0, value=0, step=1, key="tb_elec")
            meter_water = st.number_input("มิเตอร์น้ำ", min_value=0, value=0, step=1, key="tb_water")
            if "tenant_bill_extras" not in st.session_state:
                st.session_state.tenant_bill_extras = []
            extras = st.session_state.tenant_bill_extras
            for i, ex in enumerate(extras):
                c1, c2, c3 = st.columns([2, 1, 1])
                with c1:
                    st.text_input("รายการ", value=ex.get("รายการ", ""), key=f"tb_ex_lbl_{i}", disabled=True)
                with c2:
                    st.number_input("จำนวนเงิน", value=float(ex.get("จำนวนเงิน", 0)), key=f"tb_ex_amt_{i}", disabled=True, min_value=0.0)
                with c3:
                    if st.button("ลบ", key=f"tb_ex_del_{i}"):
                        extras.pop(i)
                        st.rerun()
            with st.form("tb_add_extra"):
                nl = st.text_input("รายการใหม่")
                na = st.number_input("จำนวนเงิน", min_value=0.0, value=0.0)
                if st.form_submit_button("➕ เพิ่มรายการ"):
                    if nl.strip():
                        extras.append({"รายการ": nl.strip(), "จำนวนเงิน": na})
                        st.rerun()
            total_show = sum(e.get("จำนวนเงิน", 0) for e in extras)
            st.metric("ยอดรวม (บาท)", f"{total_show:,.2f}")
            if st.button("💾 บันทึกบิล"):
                try:
                    bill_id = db.bill_create(rental["id"], billing_date, meter_elec, meter_water, status="รอชำระ")
                    for e in extras:
                        if e.get("รายการ"):
                            db.extra_charge_create(bill_id, e["รายการ"], e.get("จำนวนเงิน", 0))
                    st.session_state.tenant_created_bill_id = bill_id
                    st.session_state.tenant_bill_extras = []
                    st.session_state.tenant_create_bill_id = None
                    st.success("บันทึกบิลเรียบร้อย")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
            if st.button("ยกเลิกออกบิล"):
                st.session_state.tenant_create_bill_id = None
                st.session_state.tenant_bill_extras = []
                st.rerun()

    # พิมพ์ใบเสร็จ (หลังสร้างบิล)
    if st.session_state.tenant_created_bill_id:
        bill_id = st.session_state.tenant_created_bill_id
        bill = db.bill_get(bill_id)
        rental_id = (bill.get("การเช่าห้อง_ids") or [None])[0]
        rental = db.rental_get(rental_id) if rental_id else {}
        room_id = (rental.get("ห้องเช่า_ids") or [None])[0]
        room = db.room_get(room_id) if room_id else {}
        extra_items = db.extra_charges_list_by_bill(bill_id)
        total = bill.get("ยอดเรียกเก็บ") or sum(e.get("จำนวนเงิน", 0) for e in extra_items)
        html = html_bill(
            bill_no=bill.get("Name"),
            billing_date=bill.get("วันที่เรียกเก็บเงิน"),
            tenant_name=tenant.get("ชื่อ", ""),
            address=tenant.get("ที่อยู่", ""),
            phone=tenant.get("Phone", ""),
            room_number=room.get("หมายเลขห้อง", ""),
            meter_elec=bill.get("มิเตอร์ไฟ"),
            meter_water=bill.get("มิเตอร์น้ำ"),
            extra_items=extra_items,
            total=total,
            is_receipt=True,
        )
        st.components.v1.html(html, height=500, scrolling=True)
        st.download_button("📥 ดาวน์โหลดใบเสร็จ (HTML)", data=html, file_name=f"receipt_{bill.get('Name','bill')}.html", mime="text/html", key="dl_receipt_tenant")
        if st.button("เสร็จสิ้น"):
            st.session_state.tenant_created_bill_id = None
            st.rerun()
