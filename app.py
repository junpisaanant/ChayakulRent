# -*- coding: utf-8 -*-
"""
เว็บจัดการบิลบ้านเช่า - ฝั่งแอดมิน
ใช้ Notion + Streamlit
"""
import streamlit as st
from config import check_config

st.set_page_config(
    page_title="จัดการบิลบ้านเช่า",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ตรวจสอบการตั้งค่า
missing = check_config()
if missing:
    st.error("⚠️ กรุณาตั้งค่าในไฟล์ `.env`: " + ", ".join(missing))
    st.info("คัดลอกจาก `.env.example` แล้วกรอก NOTION_TOKEN และ Database IDs ของ Notion ทั้ง 5 ตาราง")
    st.stop()

st.markdown("# 🏠 จัดการบิลบ้านเช่า")
st.markdown("เลือกเมนูจากแถบด้านซ้าย")
st.markdown("---")
st.markdown("- **ห้องเช่า** — จัดการห้อง แสดงประวัติการเช่า ออกบิล และพิมพ์ใบเสร็จ")
st.markdown("- **ผู้เช่า** — จัดการผู้เช่า เพิ่ม/แก้ไข/ลบ เลือกห้องเช่า ดูประวัติและกราฟสถิติ")
