# -*- coding: utf-8 -*-
"""
โมดูลเชื่อมต่อ Notion API สำหรับ 5 ตาราง:
ห้องเช่า, ผู้เช่า, การเช่าห้อง, บิลห้องเช่า, ค่าใช้จ่ายเพิ่มเติม
"""
from notion_client import Client
from notion_client.errors import APIResponseError
from config import (
    NOTION_TOKEN,
    NOTION_DB_ROOMS,
    NOTION_DB_TENANTS,
    NOTION_DB_RENTALS,
    NOTION_DB_BILLS,
    NOTION_DB_EXTRA_CHARGES,
)

# --- Helpers: ดึงค่าจาก property ของ Notion ---
def _title(val):
    if not val or "title" not in val or not val["title"]:
        return ""
    return "".join(t.get("plain_text", "") for t in val["title"])

def _rich_text(val):
    if not val or "rich_text" not in val or not val["rich_text"]:
        return ""
    return "".join(t.get("plain_text", "") for t in val["rich_text"])

def _number(val):
    if not val or "number" not in val:
        return None
    return val["number"]

def _select(val):
    if not val or "select" not in val or not val["select"]:
        return None
    return val["select"].get("name")

def _date(val):
    if not val or "date" not in val or not val["date"]:
        return None
    return val["date"].get("start")

def _date_end(val):
    if not val or "date" not in val or not val["date"]:
        return None
    return val["date"].get("end")

def _relation_ids(val):
    if not val or "relation" not in val:
        return []
    return [r["id"] for r in val["relation"]]

def _formula_number(val):
    if not val or "formula" not in val:
        return None
    f = val["formula"]
    if "number" in f and f["number"] is not None:
        return f["number"]
    return None

def _email(val):
    if not val or "email" not in val:
        return ""
    return val.get("email") or ""

def _phone(val):
    if not val or "phone_number" not in val:
        return ""
    return val.get("phone_number") or ""


def get_client():
    if not NOTION_TOKEN:
        raise ValueError("NOTION_TOKEN ไม่ได้ตั้งค่าใน .env")
    return Client(auth=NOTION_TOKEN)


# --- ห้องเช่า ---
def rooms_list(sort_by_name=True):
    client = get_client()
    data = client.databases.query(
        database_id=NOTION_DB_ROOMS,
        sorts=[{"property": "หมายเลขห้อง", "direction": "ascending"}] if sort_by_name else []
    )
    out = []
    for p in data.get("results", []):
        props = p.get("properties", {})
        out.append({
            "id": p["id"],
            "หมายเลขห้อง": _title(props.get("หมายเลขห้อง")),
            "สถานที่": _select(props.get("สถานที่")),
            "การเช่าห้อง_ids": _relation_ids(props.get("การเช่าห้อง")),
        })
    return out


def room_get(room_id):
    client = get_client()
    try:
        p = client.pages.retrieve(page_id=room_id)
        props = p.get("properties", {})
        return {
            "id": p["id"],
            "หมายเลขห้อง": _title(props.get("หมายเลขห้อง")),
            "สถานที่": _select(props.get("สถานที่")),
            "การเช่าห้อง_ids": _relation_ids(props.get("การเช่าห้อง")),
        }
    except APIResponseError:
        return None


def room_create(room_number, location_select=None):
    client = get_client()
    props = {
        "หมายเลขห้อง": {"title": [{"text": {"content": str(room_number)}}]},
    }
    if location_select:
        props["สถานที่"] = {"select": {"name": location_select}}
    return client.pages.create(
        parent={"database_id": NOTION_DB_ROOMS},
        properties=props
    )["id"]


def room_update(room_id, room_number=None, location_select=None):
    client = get_client()
    props = {}
    if room_number is not None:
        props["หมายเลขห้อง"] = {"title": [{"text": {"content": str(room_number)}}]}
    if location_select is not None:
        props["สถานที่"] = {"select": {"name": location_select}}
    if not props:
        return
    client.pages.update(page_id=room_id, properties=props)


def room_delete(room_id):
    get_client().pages.update(page_id=room_id, archived=True)


# --- ผู้เช่า ---
def tenants_list(sort_by_name=True):
    client = get_client()
    data = client.databases.query(
        database_id=NOTION_DB_TENANTS,
        sorts=[{"property": "ชื่อ", "direction": "ascending"}] if sort_by_name else []
    )
    out = []
    for p in data.get("results", []):
        props = p.get("properties", {})
        out.append({
            "id": p["id"],
            "ชื่อ": _title(props.get("ชื่อ")),
            "เลขบัตรประชาชน": _number(props.get("เลขบัตรประชาชน")),
            "Email": _email(props.get("Email")),
            "Line ID": _rich_text(props.get("Line ID")),
            "Phone": _phone(props.get("Phone")),
            "ที่อยู่": _rich_text(props.get("ที่อยู่")),
            "วันเกิด": _date(props.get("วันเกิด")),
            "วันหมดอายุบัตร": _date(props.get("วันหมดอายุบัตร")),
            "สถานะการเช่า": _select(props.get("สถานะการเช่า")),
            "ประวัติการเช่าห้อง_ids": _relation_ids(props.get("ประวัติการเช่าห้อง")),
        })
    return out


def tenant_get(tenant_id):
    client = get_client()
    try:
        p = client.pages.retrieve(page_id=tenant_id)
        props = p.get("properties", {})
        return {
            "id": p["id"],
            "ชื่อ": _title(props.get("ชื่อ")),
            "เลขบัตรประชาชน": _number(props.get("เลขบัตรประชาชน")),
            "Email": _email(props.get("Email")),
            "Line ID": _rich_text(props.get("Line ID")),
            "Phone": _phone(props.get("Phone")),
            "ที่อยู่": _rich_text(props.get("ที่อยู่")),
            "วันเกิด": _date(props.get("วันเกิด")),
            "วันหมดอายุบัตร": _date(props.get("วันหมดอายุบัตร")),
            "สถานะการเช่า": _select(props.get("สถานะการเช่า")),
            "ประวัติการเช่าห้อง_ids": _relation_ids(props.get("ประวัติการเช่าห้อง")),
        }
    except APIResponseError:
        return None


def tenant_create(fields):
    client = get_client()
    props = {
        "ชื่อ": {"title": [{"text": {"content": fields.get("ชื่อ", "") or "—"}}]},
    }
    if fields.get("เลขบัตรประชาชน") is not None:
        props["เลขบัตรประชาชน"] = {"number": fields["เลขบัตรประชาชน"]}
    if fields.get("Email"):
        props["Email"] = {"email": fields["Email"]}
    if "Line ID" in fields:
        props["Line ID"] = {"rich_text": [{"text": {"content": str(fields["Line ID"] or "")}}]}
    if fields.get("Phone"):
        props["Phone"] = {"phone_number": fields["Phone"]}
    if "ที่อยู่" in fields:
        props["ที่อยู่"] = {"rich_text": [{"text": {"content": str(fields["ที่อยู่"] or "")}}]}
    if fields.get("วันเกิด"):
        props["วันเกิด"] = {"date": {"start": fields["วันเกิด"]}}
    if fields.get("วันหมดอายุบัตร"):
        props["วันหมดอายุบัตร"] = {"date": {"start": fields["วันหมดอายุบัตร"]}}
    if fields.get("สถานะการเช่า"):
        props["สถานะการเช่า"] = {"select": {"name": fields["สถานะการเช่า"]}}
    return client.pages.create(
        parent={"database_id": NOTION_DB_TENANTS},
        properties=props
    )["id"]


def tenant_update(tenant_id, fields):
    client = get_client()
    props = {}
    if "ชื่อ" in fields:
        props["ชื่อ"] = {"title": [{"text": {"content": str(fields["ชื่อ"] or "—")}}]}
    if "เลขบัตรประชาชน" in fields:
        props["เลขบัตรประชาชน"] = {"number": fields["เลขบัตรประชาชน"]}
    if "Email" in fields:
        props["Email"] = {"email": fields["Email"] or None}
    if "Line ID" in fields:
        props["Line ID"] = {"rich_text": [{"text": {"content": str(fields["Line ID"] or "")}}]}
    if "Phone" in fields:
        props["Phone"] = {"phone_number": fields["Phone"] or None}
    if "ที่อยู่" in fields:
        props["ที่อยู่"] = {"rich_text": [{"text": {"content": str(fields["ที่อยู่"] or "")}}]}
    if "วันเกิด" in fields:
        props["วันเกิด"] = {"date": {"start": fields["วันเกิด"]} if fields["วันเกิด"] else None}
    if "วันหมดอายุบัตร" in fields:
        props["วันหมดอายุบัตร"] = {"date": {"start": fields["วันหมดอายุบัตร"]} if fields["วันหมดอายุบัตร"] else None}
    if "สถานะการเช่า" in fields:
        props["สถานะการเช่า"] = {"select": {"name": fields["สถานะการเช่า"]} if fields["สถานะการเช่า"] else None}
    if not props:
        return
    client.pages.update(page_id=tenant_id, properties=props)


def tenant_delete(tenant_id):
    get_client().pages.update(page_id=tenant_id, archived=True)


# --- การเช่าห้อง ---
def rentals_list(sort_by_start_date=True):
    client = get_client()
    data = client.databases.query(
        database_id=NOTION_DB_RENTALS,
        sorts=[{"property": "วันที่เริ่มเช่า", "direction": "descending"}] if sort_by_start_date else []
    )
    out = []
    for p in data.get("results", []):
        props = p.get("properties", {})
        out.append({
            "id": p["id"],
            "Name": _title(props.get("Name")),
            "ผู้เช่า_ids": _relation_ids(props.get("ผู้เช่า")),
            "ห้องเช่า_ids": _relation_ids(props.get("ห้องเช่า")),
            "วันที่เริ่มเช่า": _date(props.get("วันที่เริ่มเช่า")),
            "วันที่สิ้นสุดการเช่า": _date(props.get("วันที่สิ้นสุดการเช่า")) or _date_end(props.get("วันที่เริ่มเช่า")),
            "บิลห้องเช่า_ids": _relation_ids(props.get("บิลห้องเช่า")),
        })
    return out


def rental_get(rental_id):
    client = get_client()
    try:
        p = client.pages.retrieve(page_id=rental_id)
        props = p.get("properties", {})
        return {
            "id": p["id"],
            "Name": _title(props.get("Name")),
            "ผู้เช่า_ids": _relation_ids(props.get("ผู้เช่า")),
            "ห้องเช่า_ids": _relation_ids(props.get("ห้องเช่า")),
            "วันที่เริ่มเช่า": _date(props.get("วันที่เริ่มเช่า")),
            "วันที่สิ้นสุดการเช่า": _date(props.get("วันที่สิ้นสุดการเช่า")) or _date_end(props.get("วันที่เริ่มเช่า")),
            "บิลห้องเช่า_ids": _relation_ids(props.get("บิลห้องเช่า")),
        }
    except APIResponseError:
        return None


def rental_create(tenant_id, room_id, start_date, end_date=None, name=None):
    client = get_client()
    props = {
        "Name": {"title": [{"text": {"content": name or f"เช่า {start_date}"}}]},
        "ผู้เช่า": {"relation": [{"id": tenant_id}]},
        "ห้องเช่า": {"relation": [{"id": room_id}]},
        "วันที่เริ่มเช่า": {"date": {"start": start_date}},
    }
    if end_date:
        props["วันที่สิ้นสุดการเช่า"] = {"date": {"start": end_date}}
    return client.pages.create(
        parent={"database_id": NOTION_DB_RENTALS},
        properties=props
    )["id"]


def rental_update_end_date(rental_id, end_date):
    get_client().pages.update(
        page_id=rental_id,
        properties={"วันที่สิ้นสุดการเช่า": {"date": {"start": end_date}}}
    )


# ห้องที่ว่าง (ไม่มี rental ที่ยังไม่สิ้นสุดในช่วงเวลาปัจจุบัน)
# เราถือว่า "ว่าง" ถ้าไม่มี rental ของห้องนี้ที่ end_date เป็น null หรือ end_date >= today
def get_available_room_ids():
    from datetime import date
    today = str(date.today())
    all_rentals = rentals_list(sort_by_start_date=False)
    occupied_room_ids = set()
    for r in all_rentals:
        end = r.get("วันที่สิ้นสุดการเช่า")
        if not end or end >= today:
            occupied_room_ids.update(r.get("ห้องเช่า_ids") or [])
    all_rooms = {room["id"]: room for room in rooms_list()}
    return [rid for rid in all_rooms if rid not in occupied_room_ids]


# --- บิลห้องเช่า ---
def bills_list():
    client = get_client()
    data = client.databases.query(
        database_id=NOTION_DB_BILLS,
        sorts=[{"property": "วันที่เรียกเก็บเงิน", "direction": "descending"}]
    )
    out = []
    for p in data.get("results", []):
        props = p.get("properties", {})
        out.append({
            "id": p["id"],
            "Name": _title(props.get("Name")),
            "การเช่าห้อง_ids": _relation_ids(props.get("การเช่าห้อง")),
            "วันที่เรียกเก็บเงิน": _date(props.get("วันที่เรียกเก็บเงิน")),
            "มิเตอร์ไฟ": _number(props.get("มิเตอร์ไฟ")),
            "มิเตอร์น้ำ": _number(props.get("มิเตอร์น้ำ")),
            "ยอดเรียกเก็บ": _formula_number(props.get("ยอดเรียกเก็บ")),
            "สถานะ": _select(props.get("สถานะ")),
        })
    return out


def bill_get(bill_id):
    client = get_client()
    try:
        p = client.pages.retrieve(page_id=bill_id)
        props = p.get("properties", {})
        return {
            "id": p["id"],
            "Name": _title(props.get("Name")),
            "การเช่าห้อง_ids": _relation_ids(props.get("การเช่าห้อง")),
            "วันที่เรียกเก็บเงิน": _date(props.get("วันที่เรียกเก็บเงิน")),
            "มิเตอร์ไฟ": _number(props.get("มิเตอร์ไฟ")),
            "มิเตอร์น้ำ": _number(props.get("มิเตอร์น้ำ")),
            "ยอดเรียกเก็บ": _formula_number(props.get("ยอดเรียกเก็บ")),
            "สถานะ": _select(props.get("สถานะ")),
        }
    except APIResponseError:
        return None


def bill_create(rental_id, billing_date, meter_elec, meter_water, status="รอชำระ", name=None):
    client = get_client()
    name = name or f"บิล {billing_date}"
    props = {
        "Name": {"title": [{"text": {"content": name}}]},
        "การเช่าห้อง": {"relation": [{"id": rental_id}]},
        "วันที่เรียกเก็บเงิน": {"date": {"start": billing_date}},
        "มิเตอร์ไฟ": {"number": meter_elec},
        "มิเตอร์น้ำ": {"number": meter_water},
        "สถานะ": {"select": {"name": status}},
    }
    return client.pages.create(
        parent={"database_id": NOTION_DB_BILLS},
        properties=props
    )["id"]


# --- ค่าใช้จ่ายเพิ่มเติม ---
def extra_charges_list_by_bill(bill_id):
    client = get_client()
    data = client.databases.query(
        database_id=NOTION_DB_EXTRA_CHARGES,
        filter={"property": "บิลห้องเช่า", "relation": {"contains": bill_id}}
    )
    out = []
    for p in data.get("results", []):
        props = p.get("properties", {})
        out.append({
            "id": p["id"],
            "รายการ": _title(props.get("รายการ")),
            "จำนวนเงิน": _number(props.get("จำนวนเงิน")) or 0,
            "บิลห้องเช่า_ids": _relation_ids(props.get("บิลห้องเช่า")),
        })
    return out


def extra_charge_create(bill_id, item_name, amount):
    client = get_client()
    return client.pages.create(
        parent={"database_id": NOTION_DB_EXTRA_CHARGES},
        properties={
            "รายการ": {"title": [{"text": {"content": str(item_name)}}]},
            "จำนวนเงิน": {"number": float(amount)},
            "บิลห้องเช่า": {"relation": [{"id": bill_id}]},
        }
    )["id"]


# rental ที่ยังไม่สิ้นสุดของห้อง (ใช้สำหรับออกบิล)
def get_active_rental_for_room(room_id):
    from datetime import date
    today = str(date.today())
    for r in get_rentals_for_room(room_id, sort_by_start=True):
        end = r.get("วันที่สิ้นสุดการเช่า")
        if not end or end >= today:
            return r
    return None


# --- อรรถประโยชน์ ---
def get_rentals_for_room(room_id, sort_by_start=True):
    all_rentals = rentals_list(sort_by_start_date=sort_by_start)
    return [r for r in all_rentals if room_id in (r.get("ห้องเช่า_ids") or [])]


def get_rentals_for_tenant(tenant_id, sort_by_start=True):
    all_rentals = rentals_list(sort_by_start_date=sort_by_start)
    return [r for r in all_rentals if tenant_id in (r.get("ผู้เช่า_ids") or [])]


def get_bills_for_rental(rental_id):
    all_bills = bills_list()
    return [b for b in all_bills if rental_id in (b.get("การเช่าห้อง_ids") or [])]


def get_bills_for_tenant(tenant_id):
    tenant_rentals = get_rentals_for_tenant(tenant_id)
    rental_ids = {r["id"] for r in tenant_rentals}
    all_bills = bills_list()
    return [b for b in all_bills if any(rid in (b.get("การเช่าห้อง_ids") or []) for rid in rental_ids)]
