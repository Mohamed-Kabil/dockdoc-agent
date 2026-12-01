"""Serveur MCP (stdio) de MaintiDoc. stdout EST le protocole : aucun print, journal dans un fichier."""
import logging
import os
import sqlite3
from pathlib import Path

from mcp.server.fastmcp import FastMCP

import maintenance as mt
from domains import D as DOMAIN

ALLOWED = set(DOMAIN["equipment_allowlist"])  # liste et base propres au domaine (MAINTIDOC_DOMAIN transmis par maintenance.call)
LOG = Path(__file__).parent / "data" / "logs" / "mcp_calls.log"
LOG.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(filename=LOG, level=logging.INFO, format="%(asctime)s %(message)s")
mcp = FastMCP("maintidoc")


def open_db(tool, equipment_id, **args):
    actor, db = os.getenv("MAINTIDOC_ACTOR"), os.getenv("MAINTIDOC_DB")
    logging.info("actor=%s tool=%s args=%s", actor, tool, dict(equipment_id=equipment_id, **args))
    if not actor or not db:
        raise ValueError("MAINTIDOC_ACTOR et MAINTIDOC_DB requis")
    if equipment_id not in ALLOWED:
        raise ValueError(f"équipement non autorisé : {equipment_id}")
    return actor, mt.connect(db)


def ticket(row):
    id_, _, actor, equipment_id, title, description, created_at = row
    return dict(ticket_id=f"MD-{id_:05d}", actor=actor, equipment_id=equipment_id, title=title,
                description=description, created_at=created_at)


@mcp.tool()
def get_equipment_history(equipment_id: str) -> dict:
    """Historique des interventions d'un équipement."""
    _, con = open_db("get_equipment_history", equipment_id)
    rows = con.execute("SELECT ticket, date, asset, observation FROM history WHERE equipment_id=? ORDER BY date",
                       (equipment_id,)).fetchall()
    return dict(equipment_id=equipment_id, history=[dict(zip(("ticket", "date", "asset", "observation"), r)) for r in rows])


@mcp.tool()
def get_open_tickets(equipment_id: str) -> dict:
    """Tickets MaintiDoc ouverts pour un équipement."""
    _, con = open_db("get_open_tickets", equipment_id)
    return dict(equipment_id=equipment_id,
                open_tickets=[ticket(r) for r in con.execute("SELECT * FROM tickets WHERE equipment_id=? ORDER BY id", (equipment_id,))])


@mcp.tool()
def create_ticket(equipment_id: str, title: str, description: str, approval_token: str) -> dict:
    """Crée un ticket, seulement avec un jeton d'approbation humaine correspondant exactement au brouillon."""
    actor, con = open_db("create_ticket", equipment_id, title=title, description=description, approval_token="***")
    con.execute("BEGIN IMMEDIATE")
    try:
        ap = con.execute("SELECT actor, equipment_id, title, description FROM approvals WHERE token=?", (approval_token,)).fetchone()
        if ap != (actor, equipment_id, title, description):
            raise ValueError("approbation absente ou ne correspondant pas exactement au brouillon")
        sel = "SELECT * FROM tickets WHERE token=?"
        if not (row := con.execute(sel, (approval_token,)).fetchone()):  # idempotent : même jeton -> même ticket
            try:
                con.execute("INSERT INTO tickets(token, actor, equipment_id, title, description, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                            (approval_token, actor, equipment_id, title, description, mt.now()))
            except sqlite3.IntegrityError:
                pass
            row = con.execute(sel, (approval_token,)).fetchone()
        con.execute("COMMIT")
        return ticket(row)
    except Exception:
        con.execute("ROLLBACK")
        raise


if __name__ == "__main__":
    mcp.run()  # stdio
