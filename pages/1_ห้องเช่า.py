# -*- coding: utf-8 -*-
"""
หน้าจอจัดการห้องเช่า: Gallery, ค้นหา, เพิ่ม, ลบ, ประวัติการเช่า, ออกบิล, พิมพ์ใบเสร็จ
"""
import streamlit as st
from datetime import date
import notion_db as db
from bill_template import html_bill

st.set_page_config(page_title="ห้องเช่า", page_icon="🚪", layout="wide")

def ensure_session():
    if "room_view_id" not in st.session_state:
        st.session_state.room_view_id = None
    if "room_create_bill_rental_id" not in st.session_state:
        st.session_state.room_create_bill_rental_id = None
    if "room_created_bill_id" not in st.session_state:
        st.session_state.room_created_bill_id = None

ensure_session()

st.markdown("# 🚪 จัดการห้องเช่า")

try:
    rooms = db.rooms_list()
except Exception as e:
    st.error(f"ไม่สามารถโหลดข้อมูลจาก Notion ได้: {e}")
    st.stop()

# ค้นหา
search = st.text_input("🔍 ค้นหาห้อง (หมายเลขห้อง หรือ สถานที่)", placeholder="พิมพ์เพื่อกรอง...")
if search:
    search = search.strip().lower()
    rooms = [r for r in rooms if search in (r.get("หมายเลขห้อง") or "").lower() or search in (r.get("สถานที่") or "").lower()]

# ปุ่มเพิ่มห้อง
col_btn, _ = st.columns([1, 5])
with col_btn:
    if st.button("➕ เพิ่มห้อง"):
        st.session_state.room_view_id = "new"

# Gallery แบบการ์ด
cols = st.columns(4)
for i, room in enumerate(rooms):
    with cols[i % 4]:
        with st.container():
            room_num = room.get("หมายเลขห้อง") or "—"
            location = room.get("สถานที่") or "—"
            st.markdown(f"### {room_num}")
            st.caption(f"📍 {location}")
            if st.button("เปิด", key=f"room_btn_{room['id']}"):
                st.session_state.room_view_id = room["id"]
                st.session_state.room_create_bill_rental_id = None
                st.session_state.room_created_bill_id = None
            st.markdown("---")

# --- ฟอร์มเพิ่มห้องใหม่ ---
if st.session_state.room_view_id == "new":
    st.markdown("---")
    st.subheader("➕ เพิ่มห้องใหม่")
    with st.form("form_new_room"):
        new_room_number = st.text_input("หมายเลขห้อง *", placeholder="เช่น 101")
        new_location = st.text_input("สถานที่ (ถ้ามี Select ใน Notion)", placeholder="เช่น อาคาร A")
        submitted = st.form_submit_button("บันทึก")
        if submitted and new_room_number.strip():
            try:
                db.room_create(new_room_number.strip(), new_location.strip() or None)
                st.success("เพิ่มห้องเรียบร้อย")
                st.session_state.room_view_id = None
                st.rerun()
            except Exception as e:
                st.error(str(e))
        elif submitted:
            st.warning("กรุณากรอกหมายเลขห้อง")
    if st.button("ยกเลิก"):
        st.session_state.room_view_id = None
        st.rerun()

# --- หน้ารายละเอียดห้อง (ประวัติการเช่า + ออกบิล + พิมพ์) ---
elif st.session_state.room_view_id and st.session_state.room_view_id != "new":
    room_id = st.session_state.room_view_id
    room = db.room_get(room_id)
    if not room:
        st.warning("ไม่พบห้องนี้")
        st.session_state.room_view_id = None
        st.rerun()

    st.markdown("---")
    st.subheader(f"ห้อง {room.get('หมายเลขห้อง')} — {room.get('สถานที่') or '-'}")

    col_back, col_edit, col_del, col_bill = st.columns([1, 1, 1, 2])
    with col_back:
        if st.button("← กลับ"):
            st.session_state.room_view_id = None
            st.session_state.room_create_bill_rental_id = None
            st.session_state.room_created_bill_id = None
            st.rerun()
    with col_edit:
        if st.button("✏️ แก้ไข"):
            st.session_state.room_edit_id = room_id
    with col_del:
        if st.button("🗑️ ลบ"):
            st.session_state.room_confirm_delete = room_id

    # แก้ไขห้อง
    if st.session_state.get("room_edit_id") == room_id:
        with st.form("form_edit_room"):
            edit_number = st.text_input("หมายเลขห้อง", value=room.get("หมายเลขห้อง") or "")
            edit_location = st.text_input("สถานที่", value=room.get("สถานที่") or "")
            if st.form_submit_button("บันทึก"):
                try:
                    db.room_update(room_id, edit_number.strip() or None, edit_location.strip() or None)
                    st.success("แก้ไขแล้ว")
                    st.session_state.room_edit_id = None
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
            if st.form_submit_button("ยกเลิก"):
                st.session_state.room_edit_id = None
                st.rerun()

    # ยืนยันลบ
    if st.session_state.get("room_confirm_delete") == room_id:
        if st.button("ยืนยันลบห้อง?"):
            try:
                db.room_delete(room_id)
                st.success("ลบแล้ว (เก็บในถังขยะ Notion)")
                st.session_state.room_view_id = None
                st.session_state.room_confirm_delete = None
                st.rerun()
            except Exception as e:
                st.error(str(e))
        if st.button("ไม่ลบ"):
            st.session_state.room_confirm_delete = None
            st.rerun()

    # ประวัติการเช่า (เรียงตามวันที่เริ่มเช่า)
    st.markdown("#### 📋 ประวัติการเช่า")
    rentals = db.get_rentals_for_room(room_id, sort_by_start=True)
    if not rentals:
        st.info("ยังไม่มีประวัติการเช่า")
    else:
        for r in rentals:
            start = r.get("วันที่เริ่มเช่า") or "—"
            end = r.get("วันที่สิ้นสุดการเช่า") or "เช่าอยู่"
            tenant_ids = r.get("ผู้เช่า_ids") or []
            tenant_names = []
            if tenant_ids:
                for tid in tenant_ids[:1]:
                    t = db.tenant_get(tid)
                    tenant_names.append(t.get("ชื่อ") if t else "—")
            tenant_name = tenant_names[0] if tenant_names else "—"
            with st.expander(f"{start} → {end} — {tenant_name}"):
                st.write("ID การเช่า:", r.get("id"))
                if st.button("ออกบิล", key=f"bill_rental_{r['id']}"):
                    st.session_state.room_create_bill_rental_id = r["id"]
                    st.rerun()

    # --- หน้าจอออกบิล (เหมือนบิลที่จะปริ๊นจริง) ---
    active = db.get_active_rental_for_room(room_id)
    if st.session_state.room_create_bill_rental_id or (active and st.button("📄 ออกบิล (ห้องที่เช่าอยู่)", key="create_bill_btn")):
        rental_id = st.session_state.room_create_bill_rental_id or (active["id"] if active else None)
        if not rental_id:
            st.warning("ไม่มีรายการเช่าที่กำลังดำเนินอยู่")
        else:
            rental = db.rental_get(rental_id)
            tenant_id = (rental.get("ผู้เช่า_ids") or [None])[0]
            tenant = db.tenant_get(tenant_id) if tenant_id else {}
            room_number = room.get("หมายเลขห้อง") or "—"

            st.markdown("---")
            st.markdown("#### 📄 ออกบิลห้องเช่า")
            billing_date = st.date_input("วันที่เรียกเก็บเงิน", value=date.today()).strftime("%Y-%m-%d")
            meter_elec = st.number_input("มิเตอร์ไฟ", min_value=0, value=0, step=1)
            meter_water = st.number_input("มิเตอร์น้ำ", min_value=0, value=0, step=1)

            st.markdown("**ค่าใช้จ่ายเพิ่มเติม**")
            if "bill_extras" not in st.session_state:
                st.session_state.bill_extras = []
            extras = st.session_state.bill_extras
            for i, ex in enumerate(extras):
                c1, c2, c3 = st.columns([2, 1, 1])
                with c1:
                    st.text_input("รายการ", value=ex.get("รายการ", ""), key=f"ex_lbl_{i}", disabled=True)
                with c2:
                    st.number_input("จำนวนเงิน", value=float(ex.get("จำนวนเงิน", 0)), key=f"ex_amt_{i}", disabled=True, min_value=0.0)
                with c3:
                    if st.button("ลบ", key=f"ex_del_{i}"):
                        extras.pop(i)
                        st.rerun()
            with st.form("add_extra"):
                new_label = st.text_input("รายการใหม่")
                new_amount = st.number_input("จำนวนเงินใหม่", min_value=0.0, value=0.0)
                if st.form_submit_button("➕ เพิ่มรายการ"):
                    if new_label.strip():
                        extras.append({"รายการ": new_label.strip(), "จำนวนเงิน": new_amount})
                        st.rerun()
                    else:
                        st.warning("กรุณากรอกรายการ")

            # คำนวณยอด (แบบง่าย: ถ้า Notion มี formula จะได้จากนั้นหลังบันทึก)
            base_total = 0  # ค่าเช่าคงที่ถ้ามี
            extra_total = sum(e.get("จำนวนเงิน", 0) for e in extras)
            total_show = base_total + extra_total
            st.metric("ยอดรวม (บาท)", f"{total_show:,.2f}")

            if st.button("💾 บันทึกบิลลง Notion"):
                try:
                    bill_id = db.bill_create(rental_id, billing_date, meter_elec, meter_water, status="รอชำระ")
                    for e in extras:
                        if e.get("รายการ"):
                            db.extra_charge_create(bill_id, e["รายการ"], e.get("จำนวนเงิน", 0))
                    st.session_state.room_created_bill_id = bill_id
                    st.session_state.bill_extras = []
                    st.session_state.room_create_bill_rental_id = None
                    st.success("บันทึกบิลเรียบร้อย")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    # --- หลังบันทึกบิล: ปุ่มพิมพ์ใบเสร็จ ---
    if st.session_state.room_created_bill_id:
        bill_id = st.session_state.room_created_bill_id
        bill = db.bill_get(bill_id)
        rental_id = (bill.get("การเช่าห้อง_ids") or [None])[0]
        rental = db.rental_get(rental_id) if rental_id else {}
        tenant_id = (rental.get("ผู้เช่า_ids") or [None])[0]
        tenant = db.tenant_get(tenant_id) if tenant_id else {}
        extra_items = db.extra_charges_list_by_bill(bill_id)
        total = bill.get("ยอดเรียกเก็บ")
        if total is None:
            total = sum(e.get("จำนวนเงิน", 0) for e in extra_items)

        st.markdown("#### 🖨️ พิมพ์ใบเสร็จ")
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
        st.download_button(
            "📥 ดาวน์โหลดใบเสร็จ (HTML)",
            data=html,
            file_name=f"receipt_{bill.get('Name', 'bill')}.html",
            mime="text/html",
        )
        if st.button("เสร็จสิ้น (กลับไปห้อง)"):
            st.session_state.room_created_bill_id = None
            st.rerun()
