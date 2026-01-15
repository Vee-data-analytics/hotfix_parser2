"""
Dash callbacks for GBVC Analytics Dashboard.
Comprehensive visualizations with business deep-dive analytics.
"""

import logging
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, html, dcc, dash_table, callback_context
import dash_bootstrap_components as dbc
from decimal import Decimal

logger = logging.getLogger(__name__)

# Avovision Color Palette
COLORS = {
    'caribbean_current': '#2f6f7a',
    'lime_green': '#a2cc39',
    'salmon': '#ef8070',
    'dark_teal': '#1d4a52',
    'light_teal': '#4a9aa7',
}

COLOR_SEQUENCE = [
    COLORS['caribbean_current'],
    COLORS['lime_green'],
    COLORS['salmon'],
    COLORS['light_teal'],
    COLORS['dark_teal'],
    '#f4d35e',
    '#6b5b95',
    '#88d8b0',
]

PRODUCT_CATEGORIES = {
    'Charcoal': {'produced': 'CharcoalProducedKgs', 'sold': 'CharcoalSoldKgs', 'revenue': 'CharcoalRevenueR'},
    'Firewood': {'produced': 'FirewoodProducedKgs', 'sold': 'FirewoodSoldKgs', 'revenue': 'FirewoodRevenueR'},
    'Biochar': {'produced': 'BiocharProducedKgs', 'sold': 'BiocharSoldKgs', 'revenue': 'BiocharRevenueR'},
    'Briquettes': {'produced': 'BriquetteProducedKgs', 'sold': 'BriquetteSoldKgs', 'revenue': 'BriquetteRevenueR'},
    'Animal Feed': {'produced': 'AnimalFeedProducedKgs', 'sold': 'AnimalFeedSoldKgs', 'revenue': 'AnimalFeedRevenueR'},
    'Potatoes': {'produced': 'PotatoProducedKgs', 'sold': 'PotatoSoldKgs', 'revenue': 'PotatoRevenueR'},
    'Crops': {'produced': 'CropTotalHarvestedKg', 'sold': 'CropTotalSoldKg', 'revenue': 'CropTotalRevenueR'},
}


def convert_decimals(df):
    """Convert Decimal columns to float."""
    for col in df.columns:
        if df[col].dtype == 'object':
            try:
                sample = df[col].dropna().iloc[0] if len(df[col].dropna()) > 0 else None
                if isinstance(sample, Decimal):
                    df[col] = df[col].apply(lambda x: float(x) if x is not None else 0)
            except (IndexError, TypeError):
                pass
    return df


def load_data():
    """Load data from Django ORM."""
    try:
        logger.info("Loading data from Django...")
        from GBVC_database.data.data_loader import load_and_process_data
        df = load_and_process_data()
        df = convert_decimals(df)
        logger.info(f"Loaded {len(df)} records with {len(df.columns)} columns")
        return df
    except Exception as e:
        logger.error(f"Error loading data: {e}", exc_info=True)
        return pd.DataFrame()


def create_kpi_card(title, value, icon, color=COLORS['caribbean_current'], subtitle=None):
    """Create a styled KPI card."""
    return dbc.Col([
        html.Div([
            html.Div([
                html.I(className=f"fas {icon}", style={'fontSize': '1.5rem', 'color': color})
            ], className="mb-2"),
            html.Div(value, className="kpi-value", style={'color': color}),
            html.Div(title, className="kpi-label"),
            html.Small(subtitle, className="text-muted") if subtitle else None
        ], className="kpi-card", style={'borderLeftColor': color})
    ], md=2, sm=6, className="mb-3")


def create_chart_card(title, chart):
    """Wrap a chart in a styled card."""
    return html.Div([
        html.H6(title, className="chart-title"),
        chart
    ], className="chart-card")


def create_metric_card(label, value, color=COLORS['caribbean_current']):
    """Create a small metric display card."""
    return html.Div([
        html.Div(value, className="metric-value", style={'color': color}),
        html.Div(label, className="metric-label")
    ], className="metric-card")


def register_callbacks(app):
    """Register all Dash callbacks."""
    
    @app.callback(
        Output('raw-data-store', 'data'),
        Input('refresh-btn', 'n_clicks'),
        prevent_initial_call=False
    )
    def store_raw_data(n_clicks):
        df = load_data()
        if df.empty:
            return None
        return df.to_dict('records')
    
    @app.callback(
        Output('business-filter', 'options'),
        Input('raw-data-store', 'data')
    )
    def populate_business_dropdown(raw_data):
        """Dynamically populate business dropdown from data."""
        options = [{'label': 'All Businesses', 'value': 'all'}]
        
        if not raw_data:
            return options
        
        df = pd.DataFrame(raw_data)
        if 'BusinessName' in df.columns:
            businesses = sorted(df['BusinessName'].dropna().unique())
            for biz in businesses:
                options.append({'label': biz, 'value': biz})
        
        return options
    
    @app.callback(
        Output('filtered-data-store', 'data'),
        [Input('raw-data-store', 'data'),
         Input('business-filter', 'value'),
         Input('cohort-filter', 'value'),
         Input('province-filter', 'value'),
         Input('date-range-picker', 'start_date'),
         Input('date-range-picker', 'end_date')]
    )
    def filter_data(raw_data, business, cohort, province, start_date, end_date):
        if not raw_data:
            return None
        
        df = pd.DataFrame(raw_data)
        
        # Apply filters
        if business and business != 'all':
            df = df[df['BusinessName'] == business]
        if cohort and cohort != 'all':
            df = df[df['CohortName'] == cohort]
        if province and province != 'all':
            df = df[df['Province'] == province]
        if start_date and 'ActivityDate' in df.columns:
            df = df[df['ActivityDate'] >= start_date]
        if end_date and 'ActivityDate' in df.columns:
            df = df[df['ActivityDate'] <= end_date]
        
        return df.to_dict('records')
    
    @app.callback(
        Output('kpi-cards-container', 'children'),
        Input('filtered-data-store', 'data')
    )
    def update_kpi_cards(data):
        if not data:
            return html.Div("No data available", className="text-muted text-center p-4")
        
        df = pd.DataFrame(data)
        
        total_records = len(df)
        unique_businesses = df['BusinessName'].nunique() if 'BusinessName' in df.columns else 0
        total_cleared = df['BushClearingHectares'].sum() if 'BushClearingHectares' in df.columns else 0
        total_restored = df['HectaresRestored'].sum() if 'HectaresRestored' in df.columns else 0
        total_charcoal = df['CharcoalProducedKgs'].sum() if 'CharcoalProducedKgs' in df.columns else 0
        total_revenue = df['TotalRevenueR'].sum() if 'TotalRevenueR' in df.columns else 0
        
        return dbc.Row([
            create_kpi_card("Activities", f"{total_records:,}", "fa-clipboard-list", COLORS['caribbean_current']),
            create_kpi_card("Businesses", f"{unique_businesses}", "fa-building", COLORS['light_teal']),
            create_kpi_card("Ha Cleared", f"{total_cleared:,.1f}", "fa-tree", COLORS['lime_green']),
            create_kpi_card("Ha Restored", f"{total_restored:,.1f}", "fa-seedling", COLORS['dark_teal']),
            create_kpi_card("Charcoal (kg)", f"{total_charcoal:,.0f}", "fa-fire", COLORS['salmon']),
            create_kpi_card("Revenue (R)", f"{total_revenue:,.0f}", "fa-coins", COLORS['caribbean_current']),
        ])
    
    @app.callback(
        Output('tab-content', 'children'),
        [Input('tabs', 'active_tab'),
         Input('filtered-data-store', 'data'),
         Input('business-filter', 'value')]
    )
    def render_tab_content(active_tab, data, selected_business):
        if not data:
            return html.Div("No data available. Please adjust your filters.", 
                          className="text-muted text-center p-5")
        
        df = pd.DataFrame(data)
        
        if active_tab == "tab-overview":
            return render_overview_tab(df)
        elif active_tab == "tab-business":
            return render_business_tab(df, selected_business)
        elif active_tab == "tab-cohort":
            return render_cohort_tab(df)
        elif active_tab == "tab-province":
            return render_province_tab(df)
        elif active_tab == "tab-activities":
            return render_activities_tab(df)
        elif active_tab == "tab-production":
            return render_production_tab(df)
        elif active_tab == "tab-data":
            return render_data_tab(df)
        
        return html.Div("Select a tab")
    
    logger.info("All callbacks registered successfully")


def render_business_tab(df, selected_business):
    """Render business analysis tab with deep-dive capabilities."""
    
    if 'BusinessName' not in df.columns:
        return html.Div("No business data available", className="text-muted p-4")
    
    # If a specific business is selected, show detailed view
    if selected_business and selected_business != 'all':
        return render_business_detail(df, selected_business)
    
    # Otherwise show business comparison/ranking view
    return render_business_overview(df)


def render_business_overview(df):
    """Render overview of all businesses with rankings."""
    charts = []
    
    # Aggregate metrics by business
    agg_cols = {
        'RecordID': 'count',
        'BushClearingHectares': 'sum',
        'HectaresRestored': 'sum',
        'TotalProductionKgs': 'sum',
        'TotalRevenueR': 'sum',
        'CharcoalProducedKgs': 'sum',
    }
    agg_cols = {k: v for k, v in agg_cols.items() if k in df.columns}
    
    biz_metrics = df.groupby('BusinessName').agg(agg_cols).reset_index()
    
    # Add cohort info
    if 'CohortName' in df.columns:
        cohort_map = df.groupby('BusinessName')['CohortName'].first()
        biz_metrics['Cohort'] = biz_metrics['BusinessName'].map(cohort_map)
    
    # Instruction card
    charts.append(dbc.Col([
        dbc.Alert([
            html.I(className="fas fa-info-circle me-2"),
            "Select a specific business from the dropdown above to see detailed analytics"
        ], color="info")
    ], md=12))
    
    # Top businesses by revenue
    if 'TotalRevenueR' in biz_metrics.columns:
        top_revenue = biz_metrics.nlargest(10, 'TotalRevenueR')
        fig_rev = px.bar(top_revenue, x='BusinessName', y='TotalRevenueR',
                        color='Cohort' if 'Cohort' in top_revenue.columns else None,
                        color_discrete_sequence=COLOR_SEQUENCE)
        fig_rev.update_layout(plot_bgcolor='white', paper_bgcolor='white',
                             xaxis_title='', yaxis_title='Revenue (R)',
                             xaxis_tickangle=-45)
        charts.append(dbc.Col([
            create_chart_card("Top 10 Businesses by Revenue", dcc.Graph(figure=fig_rev))
        ], md=6))
    
    # Top businesses by production
    if 'TotalProductionKgs' in biz_metrics.columns:
        top_prod = biz_metrics.nlargest(10, 'TotalProductionKgs')
        fig_prod = px.bar(top_prod, x='BusinessName', y='TotalProductionKgs',
                         color='Cohort' if 'Cohort' in top_prod.columns else None,
                         color_discrete_sequence=COLOR_SEQUENCE)
        fig_prod.update_layout(plot_bgcolor='white', paper_bgcolor='white',
                              xaxis_title='', yaxis_title='Production (kg)',
                              xaxis_tickangle=-45)
        charts.append(dbc.Col([
            create_chart_card("Top 10 Businesses by Production", dcc.Graph(figure=fig_prod))
        ], md=6))
    
    # Top businesses by land work
    if 'BushClearingHectares' in biz_metrics.columns:
        top_cleared = biz_metrics.nlargest(10, 'BushClearingHectares')
        fig_cleared = px.bar(top_cleared, x='BusinessName', y='BushClearingHectares',
                            color='Cohort' if 'Cohort' in top_cleared.columns else None,
                            color_discrete_sequence=COLOR_SEQUENCE)
        fig_cleared.update_layout(plot_bgcolor='white', paper_bgcolor='white',
                                 xaxis_title='', yaxis_title='Hectares Cleared',
                                 xaxis_tickangle=-45)
        charts.append(dbc.Col([
            create_chart_card("Top 10 Businesses by Hectares Cleared", dcc.Graph(figure=fig_cleared))
        ], md=6))
    
    # Top by restoration
    if 'HectaresRestored' in biz_metrics.columns:
        top_restored = biz_metrics.nlargest(10, 'HectaresRestored')
        fig_restored = px.bar(top_restored, x='BusinessName', y='HectaresRestored',
                             color='Cohort' if 'Cohort' in top_restored.columns else None,
                             color_discrete_sequence=COLOR_SEQUENCE)
        fig_restored.update_layout(plot_bgcolor='white', paper_bgcolor='white',
                                  xaxis_title='', yaxis_title='Hectares Restored',
                                  xaxis_tickangle=-45)
        charts.append(dbc.Col([
            create_chart_card("Top 10 Businesses by Restoration", dcc.Graph(figure=fig_restored))
        ], md=6))
    
    # Business activity scatter (Production vs Revenue)
    if 'TotalProductionKgs' in biz_metrics.columns and 'TotalRevenueR' in biz_metrics.columns:
        fig_scatter = px.scatter(biz_metrics, x='TotalProductionKgs', y='TotalRevenueR',
                                hover_data=['BusinessName'],
                                color='Cohort' if 'Cohort' in biz_metrics.columns else None,
                                color_discrete_sequence=COLOR_SEQUENCE,
                                size='RecordID' if 'RecordID' in biz_metrics.columns else None)
        fig_scatter.update_layout(plot_bgcolor='white', paper_bgcolor='white',
                                 xaxis_title='Total Production (kg)',
                                 yaxis_title='Total Revenue (R)')
        charts.append(dbc.Col([
            create_chart_card("Business Performance Map", dcc.Graph(figure=fig_scatter))
        ], md=12))
    
    # Business leaderboard table
    display_cols = ['BusinessName', 'Cohort', 'RecordID', 'TotalProductionKgs', 'TotalRevenueR', 
                   'BushClearingHectares', 'HectaresRestored']
    display_cols = [c for c in display_cols if c in biz_metrics.columns]
    
    col_names = {
        'BusinessName': 'Business',
        'Cohort': 'Cohort',
        'RecordID': 'Activities',
        'TotalProductionKgs': 'Production (kg)',
        'TotalRevenueR': 'Revenue (R)',
        'BushClearingHectares': 'Ha Cleared',
        'HectaresRestored': 'Ha Restored'
    }
    
    leaderboard = biz_metrics[display_cols].sort_values('TotalRevenueR' if 'TotalRevenueR' in display_cols else display_cols[-1], 
                                                        ascending=False)
    
    charts.append(dbc.Col([
        html.Div([
            html.H6("Business Leaderboard", className="chart-title"),
            dash_table.DataTable(
                columns=[{"name": col_names.get(c, c), "id": c} for c in display_cols],
                data=leaderboard.head(20).to_dict('records'),
                style_header={'backgroundColor': COLORS['caribbean_current'], 'color': 'white', 'fontWeight': 'bold'},
                style_cell={'textAlign': 'left', 'padding': '8px'},
                style_data_conditional=[{'if': {'row_index': 'odd'}, 'backgroundColor': '#f8f9fa'}],
                sort_action='native',
                page_size=10
            )
        ], className="chart-card")
    ], md=12))
    
    return dbc.Row(charts)


def render_business_detail(df, business_name):
    """Render detailed analytics for a specific business."""
    
    biz_data = df[df['BusinessName'] == business_name]
    
    if biz_data.empty:
        return html.Div(f"No data found for {business_name}", className="text-muted p-4")
    
    # Get business info
    cohort = biz_data['CohortName'].iloc[0] if 'CohortName' in biz_data.columns else 'N/A'
    province = biz_data['Province'].iloc[0] if 'Province' in biz_data.columns else 'N/A'
    owner = biz_data['BusinessOwner'].iloc[0] if 'BusinessOwner' in biz_data.columns else 'N/A'
    category = biz_data['Category'].iloc[0] if 'Category' in biz_data.columns else 'N/A'
    
    # Calculate key metrics
    total_activities = len(biz_data)
    total_revenue = biz_data['TotalRevenueR'].sum() if 'TotalRevenueR' in biz_data.columns else 0
    total_production = biz_data['TotalProductionKgs'].sum() if 'TotalProductionKgs' in biz_data.columns else 0
    total_cleared = biz_data['BushClearingHectares'].sum() if 'BushClearingHectares' in biz_data.columns else 0
    total_restored = biz_data['HectaresRestored'].sum() if 'HectaresRestored' in biz_data.columns else 0
    
    # Date range
    if 'ActivityDate' in biz_data.columns:
        first_activity = pd.to_datetime(biz_data['ActivityDate']).min()
        last_activity = pd.to_datetime(biz_data['ActivityDate']).max()
        days_active = (last_activity - first_activity).days + 1
    else:
        first_activity = last_activity = days_active = 'N/A'
    
    content = []
    
    # Business Profile Card
    profile_card = html.Div([
        dbc.Row([
            dbc.Col([
                html.H3([
                    html.I(className="fas fa-building me-3"),
                    business_name
                ], className="mb-3"),
                html.P([
                    html.Span(f"Cohort: {cohort}", className="me-4"),
                    html.Span(f"Province: {province}", className="me-4"),
                    html.Span(f"Category: {category}"),
                ], className="mb-2 opacity-75"),
                html.P([
                    html.Span(f"Owner: {owner}", className="me-4") if owner and owner != 'N/A' else None,
                    html.Span(f"Active: {first_activity.strftime('%Y-%m-%d') if hasattr(first_activity, 'strftime') else 'N/A'} to {last_activity.strftime('%Y-%m-%d') if hasattr(last_activity, 'strftime') else 'N/A'}"),
                ], className="opacity-75"),
            ], md=6),
            dbc.Col([
                dbc.Row([
                    dbc.Col([
                        html.Div([
                            html.Div(f"{total_activities}", className="business-stat-value"),
                            html.Div("Activities", className="business-stat-label")
                        ], className="business-stat")
                    ], width=3),
                    dbc.Col([
                        html.Div([
                            html.Div(f"R{total_revenue:,.0f}", className="business-stat-value"),
                            html.Div("Revenue", className="business-stat-label")
                        ], className="business-stat")
                    ], width=3),
                    dbc.Col([
                        html.Div([
                            html.Div(f"{total_production:,.0f}", className="business-stat-value"),
                            html.Div("Kg Produced", className="business-stat-label")
                        ], className="business-stat")
                    ], width=3),
                    dbc.Col([
                        html.Div([
                            html.Div(f"{total_cleared + total_restored:,.1f}", className="business-stat-value"),
                            html.Div("Ha Worked", className="business-stat-label")
                        ], className="business-stat")
                    ], width=3),
                ])
            ], md=6)
        ])
    ], className="business-profile-card")
    content.append(profile_card)
    
    charts = []
    
    # Activity Timeline
    if 'ActivityDate' in biz_data.columns:
        daily = biz_data.groupby('ActivityDate').agg({
            'RecordID': 'count',
            'TotalRevenueR': 'sum' if 'TotalRevenueR' in biz_data.columns else 'count',
            'TotalProductionKgs': 'sum' if 'TotalProductionKgs' in biz_data.columns else 'count'
        }).reset_index()
        daily.columns = ['Date', 'Activities', 'Revenue', 'Production']
        
        fig_timeline = go.Figure()
        fig_timeline.add_trace(go.Bar(
            x=daily['Date'], y=daily['Activities'],
            name='Activities', marker_color=COLORS['caribbean_current']
        ))
        fig_timeline.update_layout(plot_bgcolor='white', paper_bgcolor='white',
                                  xaxis_title='Date', yaxis_title='Activities')
        charts.append(dbc.Col([
            create_chart_card("Activity Timeline", dcc.Graph(figure=fig_timeline))
        ], md=6))
        
        # Revenue over time
        if 'TotalRevenueR' in biz_data.columns:
            fig_rev = px.area(daily, x='Date', y='Revenue',
                            color_discrete_sequence=[COLORS['lime_green']])
            fig_rev.update_layout(plot_bgcolor='white', paper_bgcolor='white')
            charts.append(dbc.Col([
                create_chart_card("Revenue Over Time", dcc.Graph(figure=fig_rev))
            ], md=6))
    
    # Product breakdown for this business
    product_data = []
    for product, cols in PRODUCT_CATEGORIES.items():
        if cols['produced'] in biz_data.columns:
            produced = biz_data[cols['produced']].sum()
            sold = biz_data[cols['sold']].sum() if cols['sold'] in biz_data.columns else 0
            revenue = biz_data[cols['revenue']].sum() if cols['revenue'] in biz_data.columns else 0
            if produced > 0 or sold > 0:
                product_data.append({
                    'Product': product,
                    'Produced': produced,
                    'Sold': sold,
                    'Revenue': revenue
                })
    
    if product_data:
        prod_df = pd.DataFrame(product_data)
        
        fig_products = go.Figure()
        fig_products.add_trace(go.Bar(name='Produced (kg)', x=prod_df['Product'], y=prod_df['Produced'],
                                     marker_color=COLORS['caribbean_current']))
        fig_products.add_trace(go.Bar(name='Sold (kg)', x=prod_df['Product'], y=prod_df['Sold'],
                                     marker_color=COLORS['lime_green']))
        fig_products.update_layout(barmode='group', plot_bgcolor='white', paper_bgcolor='white')
        charts.append(dbc.Col([
            create_chart_card("Production vs Sales by Product", dcc.Graph(figure=fig_products))
        ], md=6))
        
        # Revenue by product
        rev_df = prod_df[prod_df['Revenue'] > 0]
        if not rev_df.empty:
            fig_rev_prod = px.pie(rev_df, values='Revenue', names='Product',
                                 color_discrete_sequence=COLOR_SEQUENCE, hole=0.4)
            fig_rev_prod.update_layout(paper_bgcolor='white')
            charts.append(dbc.Col([
                create_chart_card("Revenue by Product", dcc.Graph(figure=fig_rev_prod))
            ], md=6))
    
    # Land work breakdown
    land_metrics = {
        'Bush Clearing': biz_data['BushClearingHectares'].sum() if 'BushClearingHectares' in biz_data.columns else 0,
        'Restoration': biz_data['HectaresRestored'].sum() if 'HectaresRestored' in biz_data.columns else 0,
        'Herbicide': biz_data['HerbicideAreaCovered'].sum() if 'HerbicideAreaCovered' in biz_data.columns else 0,
        'Crop Farming': biz_data['CropAreaWorkedHa'].sum() if 'CropAreaWorkedHa' in biz_data.columns else 0,
    }
    land_df = pd.DataFrame([{'Category': k, 'Hectares': v} for k, v in land_metrics.items() if v > 0])
    
    if not land_df.empty:
        fig_land = px.bar(land_df, x='Category', y='Hectares',
                         color='Category', color_discrete_sequence=COLOR_SEQUENCE)
        fig_land.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False)
        charts.append(dbc.Col([
            create_chart_card("Land Work Breakdown", dcc.Graph(figure=fig_land))
        ], md=6))
    
    # Activity types for this business
    if 'Activities' in biz_data.columns:
        all_activities = []
        for acts in biz_data['Activities'].dropna():
            if isinstance(acts, list):
                all_activities.extend(acts)
        
        if all_activities:
            act_counts = pd.Series(all_activities).value_counts().head(10).reset_index()
            act_counts.columns = ['Activity', 'Count']
            
            fig_acts = px.bar(act_counts, y='Activity', x='Count', orientation='h',
                             color='Activity', color_discrete_sequence=COLOR_SEQUENCE)
            fig_acts.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False)
            charts.append(dbc.Col([
                create_chart_card("Activity Types", dcc.Graph(figure=fig_acts))
            ], md=6))
    
    # Monthly summary
    if 'ActivityDate' in biz_data.columns:
        biz_data_copy = biz_data.copy()
        biz_data_copy['Month'] = pd.to_datetime(biz_data_copy['ActivityDate']).dt.to_period('M').astype(str)
        
        monthly = biz_data_copy.groupby('Month').agg({
            'RecordID': 'count',
            'TotalRevenueR': 'sum' if 'TotalRevenueR' in biz_data_copy.columns else 'count',
            'TotalProductionKgs': 'sum' if 'TotalProductionKgs' in biz_data_copy.columns else 'count'
        }).reset_index()
        monthly.columns = ['Month', 'Activities', 'Revenue', 'Production']
        
        fig_monthly = go.Figure()
        fig_monthly.add_trace(go.Scatter(x=monthly['Month'], y=monthly['Revenue'],
                                        mode='lines+markers', name='Revenue (R)',
                                        line=dict(color=COLORS['lime_green'], width=3)))
        fig_monthly.add_trace(go.Bar(x=monthly['Month'], y=monthly['Activities'],
                                    name='Activities', marker_color=COLORS['caribbean_current'],
                                    opacity=0.6, yaxis='y2'))
        fig_monthly.update_layout(
            plot_bgcolor='white', paper_bgcolor='white',
            yaxis=dict(title='Revenue (R)', side='left'),
            yaxis2=dict(title='Activities', side='right', overlaying='y'),
            legend=dict(x=0, y=1.1, orientation='h')
        )
        charts.append(dbc.Col([
            create_chart_card("Monthly Performance", dcc.Graph(figure=fig_monthly))
        ], md=12))
    
    # Detailed metrics cards
    metrics_row = dbc.Row([
        dbc.Col([create_metric_card("Charcoal (kg)", f"{biz_data['CharcoalProducedKgs'].sum():,.0f}" if 'CharcoalProducedKgs' in biz_data.columns else "0")], md=2),
        dbc.Col([create_metric_card("Firewood (kg)", f"{biz_data['FirewoodProducedKgs'].sum():,.0f}" if 'FirewoodProducedKgs' in biz_data.columns else "0")], md=2),
        dbc.Col([create_metric_card("Kilns Burned", f"{biz_data['KilnsBurned'].sum():,.0f}" if 'KilnsBurned' in biz_data.columns else "0")], md=2),
        dbc.Col([create_metric_card("Erosion Control", f"{biz_data['ErosionControlImplemented'].sum()}" if 'ErosionControlImplemented' in biz_data.columns else "0")], md=2),
        dbc.Col([create_metric_card("Days Active", f"{days_active}" if isinstance(days_active, int) else "N/A")], md=2),
        dbc.Col([create_metric_card("Avg Revenue/Day", f"R{total_revenue/days_active:,.0f}" if isinstance(days_active, int) and days_active > 0 else "N/A")], md=2),
    ], className="mb-4")
    
    content.append(metrics_row)
    content.append(dbc.Row(charts))
    
    return html.Div(content)


# ============ OTHER TAB RENDERERS (Unchanged) ============

def render_overview_tab(df):
    """Render overview dashboard."""
    charts = []
    
    if 'ActivityDate' in df.columns:
        daily = df.groupby('ActivityDate').agg({
            'RecordID': 'count',
            'TotalRevenueR': 'sum' if 'TotalRevenueR' in df.columns else 'count',
        }).reset_index()
        daily.columns = ['Date', 'Activities', 'Revenue']
        
        fig_timeline = go.Figure()
        fig_timeline.add_trace(go.Scatter(
            x=daily['Date'], y=daily['Activities'],
            mode='lines+markers', name='Activities',
            line=dict(color=COLORS['caribbean_current'], width=2)
        ))
        fig_timeline.update_layout(plot_bgcolor='white', paper_bgcolor='white')
        charts.append(dbc.Col([create_chart_card("Activity Timeline", dcc.Graph(figure=fig_timeline))], md=8))
    
    if 'CohortName' in df.columns:
        cohort_counts = df['CohortName'].value_counts().reset_index()
        cohort_counts.columns = ['Cohort', 'Count']
        fig_cohort = px.pie(cohort_counts, values='Count', names='Cohort',
                           color_discrete_sequence=COLOR_SEQUENCE, hole=0.4)
        fig_cohort.update_layout(paper_bgcolor='white')
        charts.append(dbc.Col([create_chart_card("By Cohort", dcc.Graph(figure=fig_cohort))], md=4))
    
    # Products
    product_data = []
    for product, cols in PRODUCT_CATEGORIES.items():
        if cols['produced'] in df.columns:
            produced = df[cols['produced']].sum()
            revenue = df[cols['revenue']].sum() if cols['revenue'] in df.columns else 0
            if produced > 0 or revenue > 0:
                product_data.append({'Product': product, 'Produced (kg)': produced, 'Revenue (R)': revenue})
    
    if product_data:
        prod_df = pd.DataFrame(product_data)
        fig_prod = px.bar(prod_df, x='Product', y='Produced (kg)', color='Product', color_discrete_sequence=COLOR_SEQUENCE)
        fig_prod.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False)
        charts.append(dbc.Col([create_chart_card("Production by Product", dcc.Graph(figure=fig_prod))], md=6))
        
        fig_rev = px.bar(prod_df, x='Product', y='Revenue (R)', color='Product', color_discrete_sequence=COLOR_SEQUENCE)
        fig_rev.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False)
        charts.append(dbc.Col([create_chart_card("Revenue by Product", dcc.Graph(figure=fig_rev))], md=6))
    
    # Land metrics
    land_data = {
        'Category': ['Bush Clearing', 'Restoration', 'Herbicide', 'Crop Farming'],
        'Hectares': [
            df['BushClearingHectares'].sum() if 'BushClearingHectares' in df.columns else 0,
            df['HectaresRestored'].sum() if 'HectaresRestored' in df.columns else 0,
            df['HerbicideAreaCovered'].sum() if 'HerbicideAreaCovered' in df.columns else 0,
            df['CropAreaWorkedHa'].sum() if 'CropAreaWorkedHa' in df.columns else 0,
        ]
    }
    land_df = pd.DataFrame(land_data)
    land_df = land_df[land_df['Hectares'] > 0]
    
    if not land_df.empty:
        fig_land = px.bar(land_df, x='Category', y='Hectares', color='Category', color_discrete_sequence=COLOR_SEQUENCE)
        fig_land.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False)
        charts.append(dbc.Col([create_chart_card("Land Work (Hectares)", dcc.Graph(figure=fig_land))], md=6))
    
    if 'Province' in df.columns:
        prov_counts = df['Province'].value_counts().reset_index()
        prov_counts.columns = ['Province', 'Count']
        fig_prov = px.bar(prov_counts, x='Province', y='Count', color='Province', color_discrete_sequence=COLOR_SEQUENCE)
        fig_prov.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False)
        charts.append(dbc.Col([create_chart_card("Activities by Province", dcc.Graph(figure=fig_prov))], md=6))
    
    return dbc.Row(charts)


def render_cohort_tab(df):
    """Render cohort analysis."""
    if 'CohortName' not in df.columns:
        return html.Div("No cohort data available", className="text-muted p-4")
    
    charts = []
    agg_cols = {k: v for k, v in {'RecordID': 'count', 'BusinessName': 'nunique', 'BushClearingHectares': 'sum',
                                   'HectaresRestored': 'sum', 'TotalProductionKgs': 'sum', 'TotalRevenueR': 'sum',
                                   'CharcoalProducedKgs': 'sum'}.items() if k in df.columns}
    
    cohort_metrics = df.groupby('CohortName').agg(agg_cols).reset_index()
    
    if 'RecordID' in cohort_metrics.columns:
        fig = px.bar(cohort_metrics, x='CohortName', y='RecordID', color='CohortName', color_discrete_sequence=COLOR_SEQUENCE)
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False, yaxis_title='Activities')
        charts.append(dbc.Col([create_chart_card("Activities by Cohort", dcc.Graph(figure=fig))], md=6))
    
    if 'BusinessName' in cohort_metrics.columns:
        fig = px.pie(cohort_metrics, values='BusinessName', names='CohortName', color_discrete_sequence=COLOR_SEQUENCE, hole=0.4)
        fig.update_layout(paper_bgcolor='white')
        charts.append(dbc.Col([create_chart_card("Businesses per Cohort", dcc.Graph(figure=fig))], md=6))
    
    if 'BushClearingHectares' in cohort_metrics.columns or 'HectaresRestored' in cohort_metrics.columns:
        fig = go.Figure()
        if 'BushClearingHectares' in cohort_metrics.columns:
            fig.add_trace(go.Bar(name='Cleared', x=cohort_metrics['CohortName'], y=cohort_metrics['BushClearingHectares'], marker_color=COLORS['lime_green']))
        if 'HectaresRestored' in cohort_metrics.columns:
            fig.add_trace(go.Bar(name='Restored', x=cohort_metrics['CohortName'], y=cohort_metrics['HectaresRestored'], marker_color=COLORS['dark_teal']))
        fig.update_layout(barmode='group', plot_bgcolor='white', paper_bgcolor='white')
        charts.append(dbc.Col([create_chart_card("Hectares by Cohort", dcc.Graph(figure=fig))], md=6))
    
    if 'TotalRevenueR' in cohort_metrics.columns:
        fig = px.bar(cohort_metrics, x='CohortName', y='TotalRevenueR', color='CohortName', color_discrete_sequence=COLOR_SEQUENCE)
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False, yaxis_title='Revenue (R)')
        charts.append(dbc.Col([create_chart_card("Revenue by Cohort", dcc.Graph(figure=fig))], md=6))
    
    return dbc.Row(charts)


def render_province_tab(df):
    """Render province analysis."""
    if 'Province' not in df.columns:
        return html.Div("No province data available", className="text-muted p-4")
    
    charts = []
    agg_cols = {k: v for k, v in {'RecordID': 'count', 'BusinessName': 'nunique', 'BushClearingHectares': 'sum',
                                   'HectaresRestored': 'sum', 'TotalProductionKgs': 'sum', 'TotalRevenueR': 'sum'}.items() if k in df.columns}
    
    prov_metrics = df.groupby('Province').agg(agg_cols).reset_index()
    
    if 'BushClearingHectares' in prov_metrics.columns:
        fig = px.bar(prov_metrics, y='Province', x='BushClearingHectares', orientation='h', color='Province', color_discrete_sequence=COLOR_SEQUENCE)
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False)
        charts.append(dbc.Col([create_chart_card("Hectares Cleared by Province", dcc.Graph(figure=fig))], md=6))
    
    if 'HectaresRestored' in prov_metrics.columns:
        fig = px.bar(prov_metrics, y='Province', x='HectaresRestored', orientation='h', color='Province', color_discrete_sequence=COLOR_SEQUENCE)
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False)
        charts.append(dbc.Col([create_chart_card("Hectares Restored by Province", dcc.Graph(figure=fig))], md=6))
    
    if 'TotalRevenueR' in prov_metrics.columns:
        fig = px.pie(prov_metrics, values='TotalRevenueR', names='Province', color_discrete_sequence=COLOR_SEQUENCE, hole=0.4)
        fig.update_layout(paper_bgcolor='white')
        charts.append(dbc.Col([create_chart_card("Revenue by Province", dcc.Graph(figure=fig))], md=6))
    
    if 'BusinessName' in prov_metrics.columns:
        fig = px.bar(prov_metrics, x='Province', y='BusinessName', color='Province', color_discrete_sequence=COLOR_SEQUENCE)
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False, yaxis_title='Businesses')
        charts.append(dbc.Col([create_chart_card("Businesses by Province", dcc.Graph(figure=fig))], md=6))
    
    return dbc.Row(charts)


def render_activities_tab(df):
    """Render activities analysis."""
    charts = []
    
    if 'Activities' in df.columns:
        all_activities = []
        for acts in df['Activities'].dropna():
            if isinstance(acts, list):
                all_activities.extend(acts)
        
        if all_activities:
            activity_counts = pd.Series(all_activities).value_counts().head(15).reset_index()
            activity_counts.columns = ['Activity', 'Count']
            
            fig = px.bar(activity_counts, y='Activity', x='Count', orientation='h', color='Activity', color_discrete_sequence=COLOR_SEQUENCE)
            fig.update_layout(plot_bgcolor='white', paper_bgcolor='white', showlegend=False, height=500)
            charts.append(dbc.Col([create_chart_card("Top Activities", dcc.Graph(figure=fig))], md=6))
            
            fig_pie = px.pie(activity_counts.head(8), values='Count', names='Activity', color_discrete_sequence=COLOR_SEQUENCE, hole=0.3)
            fig_pie.update_layout(paper_bgcolor='white')
            charts.append(dbc.Col([create_chart_card("Activity Distribution", dcc.Graph(figure=fig_pie))], md=6))
    
    if 'ActivityDate' in df.columns:
        df_copy = df.copy()
        df_copy['Week'] = pd.to_datetime(df_copy['ActivityDate']).dt.to_period('W').astype(str)
        weekly = df_copy.groupby('Week').size().reset_index(name='Count')
        
        fig = px.line(weekly, x='Week', y='Count', markers=True, color_discrete_sequence=[COLORS['caribbean_current']])
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white')
        charts.append(dbc.Col([create_chart_card("Weekly Activity Trend", dcc.Graph(figure=fig))], md=12))
    
    return dbc.Row(charts) if charts else html.Div("No activity data", className="text-muted p-4")


def render_production_tab(df):
    """Render production analytics."""
    charts = []
    
    if 'ActivityDate' in df.columns and 'TotalProductionKgs' in df.columns:
        daily = df.groupby('ActivityDate')['TotalProductionKgs'].sum().reset_index()
        fig = px.area(daily, x='ActivityDate', y='TotalProductionKgs', color_discrete_sequence=[COLORS['caribbean_current']])
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white')
        charts.append(dbc.Col([create_chart_card("Daily Production", dcc.Graph(figure=fig))], md=6))
    
    if 'ActivityDate' in df.columns and 'TotalRevenueR' in df.columns:
        daily = df.groupby('ActivityDate')['TotalRevenueR'].sum().reset_index()
        fig = px.area(daily, x='ActivityDate', y='TotalRevenueR', color_discrete_sequence=[COLORS['lime_green']])
        fig.update_layout(plot_bgcolor='white', paper_bgcolor='white')
        charts.append(dbc.Col([create_chart_card("Daily Revenue", dcc.Graph(figure=fig))], md=6))
    
    product_totals = []
    for product, cols in PRODUCT_CATEGORIES.items():
        if cols['produced'] in df.columns:
            prod_val = df[cols['produced']].sum()
            sold_val = df[cols['sold']].sum() if cols['sold'] in df.columns else 0
            rev_val = df[cols['revenue']].sum() if cols['revenue'] in df.columns else 0
            if prod_val > 0 or sold_val > 0:
                product_totals.append({'Product': product, 'Produced': prod_val, 'Sold': sold_val, 'Revenue': rev_val})
    
    if product_totals:
        prod_df = pd.DataFrame(product_totals)
        fig = go.Figure()
        fig.add_trace(go.Bar(name='Produced', x=prod_df['Product'], y=prod_df['Produced'], marker_color=COLORS['caribbean_current']))
        fig.add_trace(go.Bar(name='Sold', x=prod_df['Product'], y=prod_df['Sold'], marker_color=COLORS['lime_green']))
        fig.update_layout(barmode='group', plot_bgcolor='white', paper_bgcolor='white')
        charts.append(dbc.Col([create_chart_card("Production vs Sales", dcc.Graph(figure=fig))], md=6))
        
        rev_df = prod_df[prod_df['Revenue'] > 0]
        if not rev_df.empty:
            fig = px.pie(rev_df, values='Revenue', names='Product', color_discrete_sequence=COLOR_SEQUENCE, hole=0.4)
            fig.update_layout(paper_bgcolor='white')
            charts.append(dbc.Col([create_chart_card("Revenue by Product", dcc.Graph(figure=fig))], md=6))
    
    return dbc.Row(charts) if charts else html.Div("No production data", className="text-muted p-4")


def render_data_tab(df):
    """Render data explorer."""
    display_cols = ['ActivityDate', 'BusinessName', 'CohortName', 'Province', 'BushClearingHectares', 'HectaresRestored',
                   'CharcoalProducedKgs', 'CharcoalSoldKgs', 'CharcoalRevenueR', 'TotalProductionKgs', 'TotalRevenueR']
    display_cols = [c for c in display_cols if c in df.columns]
    
    return html.Div([
        dbc.Row([dbc.Col([
            dbc.Button([html.I(className="fas fa-download me-2"), "Export CSV"], id="export-csv-btn", className="export-btn mb-3"),
        ])]),
        html.P(f"Showing {len(df)} records", className="text-muted"),
        dash_table.DataTable(
            id='data-table',
            columns=[{"name": col, "id": col} for col in display_cols],
            data=df[display_cols].head(200).to_dict('records'),
            page_size=25,
            style_table={'overflowX': 'auto'},
            style_header={'backgroundColor': COLORS['caribbean_current'], 'color': 'white', 'fontWeight': 'bold'},
            style_cell={'textAlign': 'left', 'padding': '10px', 'fontSize': '0.875rem'},
            style_data_conditional=[{'if': {'row_index': 'odd'}, 'backgroundColor': '#f8f9fa'}],
            filter_action="native",
            sort_action="native",
            export_format="csv",
        )
    ])