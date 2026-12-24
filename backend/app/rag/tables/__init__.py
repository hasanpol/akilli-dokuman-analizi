"""Tablo soruları (F16, PLAN K-52): sayma, ortalama, oran, en çok/en az, listeleme.

Parça araması tek soruda en çok 25-30 satır gösterebilir; "kaç tane?" sorusu ise tablonun bütün
satırlarını ister. Yol:
    data.py   Excel/CSV satırları → sütun türleri ve özeti (yüklemede bir kez)
    plan.py   soru → model yalnız İŞLEM, SÜTUN ve FİLTRE seçer (dilbilgisi başka şey yazdırmaz)
    query.py  seçim → SQL'i kod kurar, SQLite hesaplar → Türkçe cevap
Model ne SQL yazar ne sayı üretir; cevaptaki her sayı veritabanından gelir.
"""

from app.rag.tables.data import Column, Table, TableInfo, build_table
from app.rag.tables.plan import Plan, PlanError, parse_plan, plan_prompt
from app.rag.tables.query import run_plan

__all__ = [
    "Column",
    "Plan",
    "PlanError",
    "Table",
    "TableInfo",
    "build_table",
    "parse_plan",
    "plan_prompt",
    "run_plan",
]
