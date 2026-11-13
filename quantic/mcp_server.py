"""The five application tools, exposed through a real stdio MCP server."""
from fastmcp import FastMCP

from quantic import retrieval, tools

mcp = FastMCP("Quantic HR", mask_error_details=True)


@mcp.tool
async def search_policy_documents(query: str, k: int = 5) -> dict:
    """Search approved synthetic company policies. Return chunk IDs, sections, snippets and citation URLs."""
    return await retrieval.search_policy_documents(query, k)


@mcp.tool
async def get_policy_section(source_id: str) -> dict:
    """Read the complete section containing a source ID returned by policy search. Copy its id exactly; never guess headings."""
    return await retrieval.get_policy_section(source_id)


@mcp.tool
async def lookup_employee_profile(employee_id: str) -> dict:
    """Read one selected synthetic employee's role, work schedule, manager and remote-work facts."""
    return tools.lookup_employee_profile(employee_id)


@mcp.tool
async def check_pto_balance(employee_id: str, start_date: str, end_date: str) -> dict:
    """Compare PTO against exact inclusive ISO dates, excluding scheduled nonwork days and company holidays.

    Returns balance/date calculations, actual business days of notice, waiting-period and blackout flags.
    Notice thresholds and approval requirements must come from retrieved policy text, not this calculator.
    Never approves leave or changes balances.
    """
    return tools.check_pto_balance(employee_id, start_date, end_date)


@mcp.tool
async def draft_hr_email(employee_id: str, subject: str, body: str) -> dict:
    """Return a mock manager-message draft only when explicitly requested. Never sends or changes HR data."""
    return tools.draft_hr_email(employee_id, subject, body)


if __name__ == "__main__":
    mcp.run(transport="stdio", show_banner=False)
