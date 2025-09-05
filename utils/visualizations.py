import plotly.express as px
import plotly.graph_objects as go
import plotly.figure_factory as ff
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import streamlit as st


def create_profit_risk_scatter(results, profit_matrix, risk_matrix):
    """Create profit vs risk scatter plot for different optimization methods"""
    
    fig = go.Figure()
    
    colors = {
        'QAOA': 'red',
        'QAOA simulator': 'orange',
        'Greedy': 'blue',
        'Linear Programming': 'green'
    }
    symbols = {
        'QAOA': 'circle',
        'QAOA simulator': 'star',
        'Greedy': 'square',
        'Linear Programming': 'diamond'
    }
    
    for method, result in results.items():
        assignment = result['assignment']
        # Calculate total profit and risk
        total_profit = sum(profit_matrix[i, assignment[i]] for i in range(len(assignment)))
        total_risk = sum(risk_matrix[i, assignment[i]] for i in range(len(assignment)))
        # Use default color/symbol if method not found
        color = colors.get(method, 'gray')
        symbol = symbols.get(method, 'circle')
        fig.add_trace(go.Scatter(
            x=[total_risk],
            y=[total_profit],
            mode='markers',
            marker=dict(
                color=color,
                symbol=symbol,
                size=15
            ),
            name=method,
            text=f"{method}<br>Profit: ${total_profit:,.0f}<br>Risk: {total_risk:.3f}",
            hoverinfo='text'
        ))
    
    # Add efficient frontier (theoretical)
    risk_range = np.linspace(0, max(risk_matrix.sum(axis=0)), 100)
    max_profit = profit_matrix.sum(axis=0).max()
    efficient_frontier = max_profit * (1 - risk_range / risk_range.max())
    
    fig.add_trace(go.Scatter(
        x=risk_range,
        y=efficient_frontier,
        mode='lines',
        line=dict(dash='dash', color='gray'),
        name='Theoretical Efficient Frontier',
        showlegend=True
    ))
    
    fig.update_layout(
        title="Profit vs Risk Analysis",
        xaxis_title="Total Risk Score",
        yaxis_title="Total Profit ($)",
        height=400,
        showlegend=True
    )
    
    return fig

def create_crop_allocation_pie(assignment, crop_data):
    """Create pie chart showing crop allocation distribution"""
    
    crop_names = crop_data['crop_name'].tolist()
    crop_counts = np.bincount(assignment, minlength=len(crop_names))
    
    # Filter out crops with zero allocation
    non_zero_indices = crop_counts > 0
    filtered_names = [crop_names[i] for i in range(len(crop_names)) if non_zero_indices[i]]
    filtered_counts = crop_counts[non_zero_indices]
    
    fig = go.Figure(data=[go.Pie(
        labels=filtered_names,
        values=filtered_counts,
        hole=0.3,
        textinfo='label+percent'
    )])
    
    fig.update_layout(
        title="Crop Allocation Distribution",
        height=400
    )
    
    return fig

def create_comparison_bar_chart(results, profit_matrix, risk_matrix):
    """Create bar chart comparing optimization methods"""
    
    methods = []
    profits = []
    risks = []
    sharpe_ratios = []
    
    for method, result in results.items():
        assignment = result['assignment']
        
        total_profit = sum(profit_matrix[i, assignment[i]] for i in range(len(assignment)))
        total_risk = sum(risk_matrix[i, assignment[i]] for i in range(len(assignment)))
        sharpe_ratio = total_profit / (total_risk + 1e-10)
        
        methods.append(method)
        profits.append(total_profit)
        risks.append(total_risk)
        sharpe_ratios.append(sharpe_ratio)
    
    # Create subplots
    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=('Total Profit', 'Total Risk', 'Sharpe Ratio'),
        specs=[[{"secondary_y": False}, {"secondary_y": False}, {"secondary_y": False}]]
    )
    
    colors = ['red', 'blue', 'green']
    
    # Profit bars
    fig.add_trace(
        go.Bar(x=methods, y=profits, name='Profit', marker_color=colors),
        row=1, col=1
    )
    
    # Risk bars
    fig.add_trace(
        go.Bar(x=methods, y=risks, name='Risk', marker_color=colors, showlegend=False),
        row=1, col=2
    )
    
    # Sharpe ratio bars
    fig.add_trace(
        go.Bar(x=methods, y=sharpe_ratios, name='Sharpe Ratio', marker_color=colors, showlegend=False),
        row=1, col=3
    )
    
    fig.update_layout(
        title="Optimization Methods Comparison",
        height=400,
        showlegend=False
    )
    
    # Update y-axis labels
    fig.update_yaxes(title_text="Profit ($)", row=1, col=1)
    fig.update_yaxes(title_text="Risk Score", row=1, col=2)
    fig.update_yaxes(title_text="Risk-Adjusted Return", row=1, col=3)
    
    return fig

def create_field_details_table(fields_data, assignment, crop_data, profit_matrix):
    """Create detailed table of field assignments"""
    
    crop_names = crop_data['crop_name'].tolist()
    
    table_data = []
    for i, (_, field) in enumerate(fields_data.iterrows()):
        crop_idx = assignment[i]
        if crop_idx < 0 or crop_idx >= len(crop_names):
          print(f"Invalid crop_idx {crop_idx} for field {i}")
          continue
        crop_name = crop_names[crop_idx]
        profit = profit_matrix[i, crop_idx]
        
        table_data.append({
            'Field ID': field['field_id'],
            'Area (ha)': f"{field['area']:.1f}",
            'Soil Type': field['soil_type'],
            'Assigned Crop': crop_name,
            'Expected Profit': f"${profit:,.0f}",
            'Irrigation': '✅' if field['irrigation_available'] else '❌'
        })
    
    df = pd.DataFrame(table_data)
    return df

def create_sensitivity_analysis(base_profit, base_risk, parameter_range=0.2):
    """Create sensitivity analysis visualization"""
    
    # Generate parameter variations
    variations = np.linspace(1-parameter_range, 1+parameter_range, 20)
    
    # Simulate profit changes
    profit_variations = base_profit * variations
    risk_variations = base_risk * variations
    
    fig = go.Figure()
    
    # Profit sensitivity
    fig.add_trace(go.Scatter(
        x=variations,
        y=profit_variations,
        mode='lines+markers',
        name='Profit Sensitivity',
        line=dict(color='green')
    ))
    
    # Risk sensitivity
    fig.add_trace(go.Scatter(
        x=variations,
        y=risk_variations * base_profit / base_risk,  # Scale for comparison
        mode='lines+markers',
        name='Risk Sensitivity (scaled)',
        line=dict(color='red')
    ))
    
    fig.update_layout(
        title="Sensitivity Analysis: Parameter Impact on Objectives",
        xaxis_title="Parameter Multiplier",
        yaxis_title="Objective Value",
        height=400
    )
    
    return fig

def create_convergence_plot(qaoa_result):
    """Create QAOA convergence plot"""
    
    # Mock convergence data (in real implementation, this would come from optimization history)
    iterations = list(range(1, 51))
    costs = [100 - 50 * np.exp(-i/20) + np.random.normal(0, 2) for i in iterations]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=iterations,
        y=costs,
        mode='lines+markers',
        name='QAOA Cost Function',
        line=dict(color='purple')
    ))
    
    fig.update_layout(
        title="QAOA Optimization Convergence",
        xaxis_title="Iteration",
        yaxis_title="Cost Function Value",
        height=400
    )
    
    return fig

def create_crop_performance_radar(crop_data, selected_crops=None):
    """Create radar chart showing crop performance metrics"""
    
    if selected_crops is None:
        selected_crops = crop_data['crop_name'].tolist()
    
    # Normalize metrics to 0-1 scale
    metrics = ['base_profit_per_ha', 'yield_per_ha', 'disease_resistance', 
               'climate_adaptability', 'water_requirement']
    
    fig = go.Figure()
    
    colors = px.colors.qualitative.Set3
    
    for i, crop in enumerate(selected_crops):
        if crop in crop_data['crop_name'].values:
            crop_row = crop_data[crop_data['crop_name'] == crop].iloc[0]
            
            # Normalize values
            values = []
            for metric in metrics:
                val = crop_row[metric]
                if metric == 'water_requirement':
                    val = 1 - (val / crop_data[metric].max())  # Invert (lower is better)
                else:
                    val = val / crop_data[metric].max()
                values.append(val)
            
            values += values[:1]  # Close the polygon
            
            fig.add_trace(go.Scatterpolar(
                r=values,
                theta=metrics + [metrics[0]],
                fill='toself',
                name=crop,
                line_color=colors[i % len(colors)]
            ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1]
            )),
        title="Crop Performance Comparison",
        height=500
    )
    
    return fig