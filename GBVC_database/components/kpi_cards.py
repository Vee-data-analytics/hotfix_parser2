"""
KPI card components.
"""

from dash import html
import dash_bootstrap_components as dbc  # ✅ CORRECT


def create_kpi_cards_grid(kpis):
    """Render KPI cards row with Profit."""
    cards = [
        _wrap_card(
            create_kpi_card(
                title="Total Hectares",
                value=kpis.get("total_hectares", 0),
                icon="🌍",
                color="success",
                suffix=" ha",
            )
        ),
        _wrap_card(
            create_kpi_card(
                title="Charcoal Production",
                value=kpis.get("total_charcoal_produced", 0),
                icon="🔥",
                color="primary",
                suffix=" kg",
            )
        ),
        _wrap_card(
            create_kpi_card(
                title="Revenue",
                value=kpis.get("total_revenue", 0),
                icon="💰",
                color="info",
                prefix="R",
            )
        ),
        _wrap_card(
            create_kpi_card(
                title="Profit",
                value=kpis.get("total_profit", 0),
                icon="📈",
                color="warning" if kpis.get("total_profit", 0) > 0 else "danger",
                prefix="R",
            )
        ),
    ]
    return dbc.Row(cards, className="g-3")


def _wrap_card(card):
    return dbc.Col(card, lg=3, md=6, sm=12)


def create_kpi_card(title, value, icon, color="primary", prefix="", suffix=""):
    """Return single KPI card."""
    formatted = format_number(value, prefix=prefix, suffix=suffix)
    return dbc.Card(
        dbc.CardBody([
            html.Div([
                html.Span(icon, className="fs-1 me-2"),
                html.Span(title, className="text-muted"),
            ], className="d-flex align-items-center mb-2"),
            html.H2(formatted, className=f"text-{color}"),
        ]),
        className="h-100 shadow-sm",
    )


def format_number(value, prefix="", suffix=""):
    """Format numeric values for display."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "N/A"
    
    if number >= 1_000_000:
        return f"{prefix}{number / 1_000_000:.2f}M{suffix}"
    if number >= 1_000:
        return f"{prefix}{number / 1_000:.1f}K{suffix}"
    return f"{prefix}{number:,.2f}{suffix}"