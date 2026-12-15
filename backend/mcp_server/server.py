"""MCP-сервер инструментов учёта и записи для агента ПромТех."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mcp.server.mcpserver import MCPServer
from pydantic import BaseModel, Field

from app.tools import create_ticket, get_equipment_status

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parents[1] / "data"))
OUTBOX_DIR = Path(os.getenv("OUTBOX_DIR", Path(__file__).resolve().parents[1] / "outbox"))

mcp = MCPServer("EquipmentTools")


class GetStatusInput(BaseModel):
    equipment_id: str = Field(description="Код оборудования из реестра")
    why: str = Field(default="", description="Зачем нужен этот шаг")


class CreateTicketInput(BaseModel):
    equipment_id: str = Field(description="Код оборудования из реестра")
    problem: str = Field(description="Описание проблемы")
    priority: str = Field(description="низкий | средний | высокий | критический")
    reason: str = Field(description="Основание из фактов инструментов")
    why: str = Field(default="", description="Зачем нужен этот шаг")


@mcp.tool()
def get_equipment_status_tool(args: GetStatusInput) -> dict:
    """Статус оборудования из оперативного учёта."""
    return get_equipment_status(args.equipment_id, DATA_DIR)


@mcp.tool()
def create_ticket_tool(args: CreateTicketInput) -> dict:
    """Создать заявку на обслуживание."""
    return create_ticket(
        args.equipment_id, args.problem, args.priority, args.reason, DATA_DIR, OUTBOX_DIR
    )


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host=os.getenv("MCP_HOST", "127.0.0.1"),
        port=int(os.getenv("MCP_PORT", "8001")),
    )