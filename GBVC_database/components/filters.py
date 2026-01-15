"""
Filter components for GBVC Analytics Dashboard.
Includes dynamic business filter populated from data.
"""

import dash_bootstrap_components as dbc
from dash import dcc, html
from datetime import datetime, timedelta

# Avovision Colors
COLORS = {
    'caribbean_current': '#2f6f7a',
    'lime_green': '#a2cc39',
}

# Cohort choices (matching Django model)
COHORT_CHOICES = [
    {'label': 'All Cohorts', 'value': 'all'},
    {'label': 'Matatiele Incubation', 'value': 'matatiele_incubation'},
    {'label': 'Limpopo', 'value': 'limpopo'},
    {'label': 'North West', 'value': 'north_west'},
    {'label': 'Mpumalanga', 'value': 'mpumalanga'},
    {'label': 'Nedbank Green Ventures', 'value': 'nedbank_green_ventures'},
]

# Province choices (matching Django model)
PROVINCE_CHOICES = [
    {'label': 'All Provinces', 'value': 'all'},
    {'label': 'Eastern Cape', 'value': 'EC'},
    {'label': 'Limpopo', 'value': 'LP'},
    {'label': 'Mpumalanga', 'value': 'MP'},
    {'label': 'North West', 'value': 'NW'},
    {'label': 'Western Cape', 'value': 'WC'},
]


def create_filters():
    """Create the filter panel for the dashboard."""
    return dbc.Row([
        # Business Filter (populated dynamically)
        dbc.Col([
            html.Label("Business", className="fw-bold mb-2", 
                      style={'color': COLORS['caribbean_current']}),
            dcc.Dropdown(
                id='business-filter',
                options=[{'label': 'All Businesses', 'value': 'all'}],
                value='all',
                clearable=False,
                placeholder="Select a business...",
                style={'borderColor': COLORS['caribbean_current']}
            )
        ], md=3, sm=6, className="mb-3"),
        
        # Cohort Filter
        dbc.Col([
            html.Label("Cohort", className="fw-bold mb-2", 
                      style={'color': COLORS['caribbean_current']}),
            dcc.Dropdown(
                id='cohort-filter',
                options=COHORT_CHOICES,
                value='all',
                clearable=False,
                style={'borderColor': COLORS['caribbean_current']}
            )
        ], md=2, sm=6, className="mb-3"),
        
        # Province Filter
        dbc.Col([
            html.Label("Province", className="fw-bold mb-2",
                      style={'color': COLORS['caribbean_current']}),
            dcc.Dropdown(
                id='province-filter',
                options=PROVINCE_CHOICES,
                value='all',
                clearable=False
            )
        ], md=2, sm=6, className="mb-3"),
        
        # Date Range Picker
        dbc.Col([
            html.Label("Date Range", className="fw-bold mb-2",
                      style={'color': COLORS['caribbean_current']}),
            dcc.DatePickerRange(
                id='date-range-picker',
                start_date=datetime.now() - timedelta(days=365),
                end_date=datetime.now(),
                display_format='YYYY-MM-DD',
                style={'width': '100%'}
            )
        ], md=3, sm=12, className="mb-3"),
        
        # Quick Date Buttons
        dbc.Col([
            html.Label("Quick Select", className="fw-bold mb-2",
                      style={'color': COLORS['caribbean_current']}),
            html.Div([
                dbc.ButtonGroup([
                    dbc.Button("7D", id="btn-7d", size="sm", outline=True, 
                              color="secondary", className="me-1"),
                    dbc.Button("30D", id="btn-30d", size="sm", outline=True,
                              color="secondary", className="me-1"),
                    dbc.Button("90D", id="btn-90d", size="sm", outline=True,
                              color="secondary", className="me-1"),
                    dbc.Button("All", id="btn-all", size="sm", outline=True,
                              color="secondary"),
                ])
            ])
        ], md=2, sm=12, className="mb-3"),
    ])