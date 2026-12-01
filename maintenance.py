"""Données de maintenance (SQLite), approbation humaine et client MCP synchrone. Aucun modèle ici."""
import asyncio
import json
import os
import re
import secrets
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pymupdf

from domains import D, NAME

ROOT = Path(__file__).parent
DB = Path(os.getenv("MAINTIDOC_DB", D["mcp_db"]))  # une base par domaine
SERVER = ROOT / "mcp_server.py"
PDF = ROOT / "Manuel_Maintenance_SAN_Projet_Integrateur.pdf"
EQUIPMENT = D["equipment_allowlist"][0]  # machine par défaut (SAN : la seule)
SCHEMA = """
CREATE TABLE IF NOT EXISTS history(ticket TEXT PRIMARY KEY, date TEXT, equipment_id TEXT, asset TEXT, observation TEXT);
CREATE TABLE IF NOT EXISTS approvals(token TEXT PRIMARY KEY, actor TEXT, equipment_id TEXT, title TEXT, description TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, token TEXT UNIQUE, actor TEXT, equipment_id TEXT, title TEXT,
                                   description TEXT, created_at TEXT);"""


def connect(db):
    """Connexion (autocommit) ; base créée et historique semé depuis la page 7 du manuel à la première utilisation."""
    Path(db).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db, timeout=10, isolation_level=None)
    con.executescript(SCHEMA)
    if not con.execute("SELECT 1 FROM history").fetchone() and D["history"] is not None:  # registre de la config (RTCH : démo)
        con.executemany("INSERT OR IGNORE INTO history VALUES (?, ?, ?, ?, ?)", D["history"])
    elif not con.execute("SELECT 1 FROM history").fetchone():
        rows = re.findall(r"(INC-\d+)\s+(\d{4}-\d{2}-\d{2})\s{2,}(.+?)\s{2,}(.+)", pymupdf.open(PDF)[6].get_text("text", sort=True))
        con.executemany("INSERT OR IGNORE INTO history VALUES (?, ?, ?, ?, ?)", [(t, d, EQUIPMENT, a, o) for t, d, a, o in rows])
    return con


def now():
    return datetime.now().isoformat(timespec="seconds")


def approve(actor, equipment_id, title, description, db=None):
    """Appelée UNIQUEMENT par le clic humain « Approuver » ; jamais exposée comme outil MCP."""
    token = secrets.token_urlsafe()
    with connect(db or DB) as con:
        con.execute("INSERT INTO approvals VALUES (?, ?, ?, ?, ?, ?)", (token, actor, equipment_id, title, description, now()))
    return token


def call(tool, actor, db=None, **args):
    """Un appel d'outil MCP : serveur stdio lancé, initialize, call_tool, fermé."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def go():
        env = {**os.environ, "MAINTIDOC_ACTOR": actor, "MAINTIDOC_DB": str(db or DB), "MAINTIDOC_DOMAIN": NAME}
        params = StdioServerParameters(command=sys.executable, args=[str(SERVER.resolve())], env=env)
        async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            return await s.call_tool(tool, args)
    res = asyncio.run(go())
    if res.isError:
        raise RuntimeError(res.content[0].text if res.content else f"{tool} : erreur")
    return res.structuredContent or json.loads(res.content[0].text)


def render(tool, data):
    """Sortie MCP en phrases anglaises (RTCH), avant le reranking et dans les preuves ; None = garder le JSON (SAN)."""
    if D["language"] != "en":
        return None
    eq = data["equipment_id"]
    if tool == "get_equipment_history":
        rows = [f"{h['ticket']} on {h['date']}, {h['asset']}: {h['observation']}" for h in data["history"]]
        return f"Maintenance history of {eq} (demo registry): " + (" ".join(rows) if rows else "no intervention recorded.")
    rows = [f"{t['ticket_id']} created on {t['created_at'][:10]}: {t['title']}." for t in data["open_tickets"]]
    return f"Open MaintiDoc tickets for {eq}: " + (" ".join(rows) if rows else "none.")
