# -*- coding: utf-8 -*-
import os
from dotenv import load_dotenv

load_dotenv()

NOTION_TOKEN = os.getenv("NOTION_TOKEN")
NOTION_DB_ROOMS = os.getenv("NOTION_DB_ROOMS")
NOTION_DB_TENANTS = os.getenv("NOTION_DB_TENANTS")
NOTION_DB_RENTALS = os.getenv("NOTION_DB_RENTALS")
NOTION_DB_BILLS = os.getenv("NOTION_DB_BILLS")
NOTION_DB_EXTRA_CHARGES = os.getenv("NOTION_DB_EXTRA_CHARGES")

def check_config():
    missing = []
    if not NOTION_TOKEN:
        missing.append("NOTION_TOKEN")
    if not NOTION_DB_ROOMS:
        missing.append("NOTION_DB_ROOMS")
    if not NOTION_DB_TENANTS:
        missing.append("NOTION_DB_TENANTS")
    if not NOTION_DB_RENTALS:
        missing.append("NOTION_DB_RENTALS")
    if not NOTION_DB_BILLS:
        missing.append("NOTION_DB_BILLS")
    if not NOTION_DB_EXTRA_CHARGES:
        missing.append("NOTION_DB_EXTRA_CHARGES")
    return missing
