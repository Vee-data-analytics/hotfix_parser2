"""
GBVC Analytics Dashboard - Django WSGI Integration.
Enhanced with Avovision branding and interactive analytics.
"""

import os
import sys
import logging

# Allow sync ORM calls in async-detected context
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"

# Django setup
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'main.settings')

import django
django.setup()

import dash
import dash_bootstrap_components as dbc
from dash import html, dcc

from GBVC_database.components.filters import create_filters
from GBVC_database.components.kpi_cards import create_kpi_cards_grid
from GBVC_database.callbacks.filter_callbacks import register_callbacks

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# Avovision Brand Colors
COLORS = {
    'caribbean_current': '#2f6f7a',
    'lime_green': '#a2cc39',
    'salmon': '#ef8070',
    'dark_teal': '#1d4a52',
    'light_teal': '#4a9aa7',
    'white': '#ffffff',
    'light_gray': '#f8f9fa',
    'dark_gray': '#343a40',
}

# Custom index string with embedded CSS
INDEX_STRING = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
            .main-header {
                background: linear-gradient(135deg, #2f6f7a 0%, #1d4a52 100%);
                color: white;
                padding: 1.5rem 2rem;
                border-radius: 12px;
                margin-bottom: 1.5rem;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            }
            .kpi-card {
                background: white;
                border-radius: 12px;
                padding: 1.25rem;
                box-shadow: 0 2px 8px rgba(0,0,0,0.08);
                border-left: 4px solid #2f6f7a;
                transition: transform 0.2s, box-shadow 0.2s;
            }
            .kpi-card:hover {
                transform: translateY(-2px);
                box-shadow: 0 4px 12px rgba(0,0,0,0.12);
            }
            .kpi-value {
                font-size: 2rem;
                font-weight: 700;
                color: #2f6f7a;
            }
            .kpi-label {
                font-size: 0.875rem;
                color: #343a40;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }
            .chart-card {
                background: white;
                border-radius: 12px;
                padding: 1.5rem;
                box-shadow: 0 2px 8px rgba(0,0,0,0.08);
                margin-bottom: 1.5rem;
            }
            .chart-title {
                font-size: 1.1rem;
                font-weight: 600;
                color: #1d4a52;
                margin-bottom: 1rem;
                padding-bottom: 0.5rem;
                border-bottom: 2px solid #a2cc39;
            }
            .filter-section {
                background: white;
                border-radius: 12px;
                padding: 1.5rem;
                box-shadow: 0 2px 8px rgba(0,0,0,0.08);
                margin-bottom: 1.5rem;
            }
            .nav-tabs .nav-link {
                color: #2f6f7a;
                border: none;
                padding: 0.75rem 1.5rem;
                font-weight: 500;
            }
            .nav-tabs .nav-link.active {
                color: white;
                background: #2f6f7a;
                border-radius: 8px 8px 0 0;
            }
            .export-btn {
                background: #a2cc39;
                border: none;
                color: white;
                font-weight: 500;
            }
            .export-btn:hover {
                background: #8fb830;
                color: white;
            }
            .business-profile-card {
                background: linear-gradient(135deg, #2f6f7a 0%, #1d4a52 100%);
                color: white;
                border-radius: 12px;
                padding: 1.5rem;
                margin-bottom: 1.5rem;
            }
            .business-stat {
                background: rgba(255,255,255,0.1);
                border-radius: 8px;
                padding: 1rem;
                text-align: center;
            }
            .business-stat-value {
                font-size: 1.5rem;
                font-weight: 700;
            }
            .business-stat-label {
                font-size: 0.75rem;
                opacity: 0.8;
                text-transform: uppercase;
            }
            .metric-card {
                background: white;
                border-radius: 8px;
                padding: 1rem;
                text-align: center;
                box-shadow: 0 2px 4px rgba(0,0,0,0.05);
            }
            .metric-value {
                font-size: 1.25rem;
                font-weight: 600;
                color: #2f6f7a;
            }
            .metric-label {
                font-size: 0.75rem;
                color: #343a40;
            }
            body {
                background-color: #f8f9fa;
            }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''

# Create Dash app
app = dash.Dash(
    __name__,
    title="GBVC Analytics Dashboard",
    external_stylesheets=[dbc.themes.BOOTSTRAP, dbc.icons.FONT_AWESOME],
    suppress_callback_exceptions=True,
    routes_pathname_prefix='/',
    requests_pathname_prefix='/green-business/analytics/dash/',
    index_string=INDEX_STRING,
)

server = app.server

# Layout
app.layout = dbc.Container([
    # Data stores
    dcc.Store(id='raw-data-store'),
    dcc.Store(id='filtered-data-store'),
    dcc.Store(id='user-context-store'),
    dcc.Store(id='business-list-store'),
    
    

    
    # Header
    html.Div([
        dbc.Row([
            dbc.Col([
                html.A([
                    html.I(className="fas fa-arrow-left me-2"),
                    "Back to Dashboard"
                ], href="/green-business/admin/dashboard/", className="btn btn-outline-light btn-sm mb-3"),
                html.H1([
                    html.I(className="fas fa-leaf me-3"),
                    "GBVC Analytics Playground"
                ], className="mb-2"),
                html.P(
                    "Interactive insights across cohorts, production, and revenue performance",
                    className="mb-0 opacity-75"
                ),
            ], md=8),
            dbc.Col([
                dbc.Button([
                    html.I(className="fas fa-download me-2"),
                    "Export Report"
                ], id="export-report-btn", className="export-btn me-2"),
                dbc.Button([
                    html.I(className="fas fa-sync-alt me-2"),
                    "Refresh"
                ], id="refresh-btn", outline=True, color="light"),
            ], md=4, className="text-end d-flex align-items-center justify-content-end"),
        ]),
    ], className="main-header"),
    
    # Filters Section
    html.Div([
        html.H5([
            html.I(className="fas fa-filter me-2"),
            "Filters & Controls"
        ], className="mb-3", style={'color': COLORS['caribbean_current']}),
        create_filters()
    ], className="filter-section"),
    
    # KPI Cards Row
    html.Div(id='kpi-cards-container', className="mb-4"),
    
    # Main Tabs
    dbc.Tabs([
        dbc.Tab(label="Overview", tab_id="tab-overview", 
                active_label_style={"backgroundColor": COLORS['caribbean_current'], "color": "white"}),
        dbc.Tab(label="By Business", tab_id="tab-business",
                active_label_style={"backgroundColor": COLORS['caribbean_current'], "color": "white"}),
        dbc.Tab(label="By Cohort", tab_id="tab-cohort",
                active_label_style={"backgroundColor": COLORS['caribbean_current'], "color": "white"}),
        dbc.Tab(label="By Province", tab_id="tab-province",
                active_label_style={"backgroundColor": COLORS['caribbean_current'], "color": "white"}),
        dbc.Tab(label="Activities", tab_id="tab-activities",
                active_label_style={"backgroundColor": COLORS['caribbean_current'], "color": "white"}),
        dbc.Tab(label="Production", tab_id="tab-production",
                active_label_style={"backgroundColor": COLORS['caribbean_current'], "color": "white"}),
        dbc.Tab(label="Data Explorer", tab_id="tab-data",
                active_label_style={"backgroundColor": COLORS['caribbean_current'], "color": "white"}),
    ], id="tabs", active_tab="tab-overview", className="mb-4"),
    
    # Tab Content
    html.Div(id='tab-content'),
    
    # Footer
    html.Hr(className="mt-5"),
    html.Footer([
        html.P([
            "© 2025 Avovision - Green Business Value Chain Analytics | ",
            html.A("Documentation", href="#", className="text-muted"),
            " | ",
            html.A("Support", href="#", className="text-muted"),
        ], className="text-center text-muted")
    ])
    
], fluid=True, className="p-4")

# Register callbacks
register_callbacks(app)

logger.info("Dash app initialized successfully")