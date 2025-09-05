import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from utils.optimization import calculate_solution_metrics
from utils.visualizations import (
     create_profit_risk_scatter, create_comparison_bar_chart,
    create_crop_allocation_pie, create_field_details_table, create_sensitivity_analysis
)
import plotly.figure_factory as ff

st.set_page_config(page_title="Results Analysis", page_icon="📊", layout="wide")

st.title("📊 Results Analysis & Comparison")
st.markdown("Comprehensive analysis and visualization of optimization results with performance comparisons.")

# Check prerequisites
if 'optimization_results' not in st.session_state or st.session_state.optimization_results is None:
    st.error("⚠ No optimization results found. Please run optimization first.")
    st.info("👈 Go to *Optimization* page to run algorithms and generate results.")
    st.stop()

# Check for required data
fields_available = 'fields_data' in st.session_state and not st.session_state.fields_data.empty
crops_available = 'crop_database' in st.session_state and not st.session_state.crop_database.empty
matrices_available = 'profit_matrix' in st.session_state and 'risk_matrix' in st.session_state

if not all([fields_available, crops_available, matrices_available]):
    st.error("⚠ Required data missing. Please complete the full optimization workflow.")
    st.stop()

# Get successful results
results = st.session_state.optimization_results
successful_results = {k: v for k, v in results.items() if 'assignment' in v and 'error' not in v}

if not successful_results:
    st.error("❌ No successful optimization results found.")
    st.stop()

# Main analysis tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🏆 Performance Comparison", 
    "🗺 Field Analysis", 
    "📈 Financial Analysis", 
    "🔬 Sensitivity Analysis", 
    "📋 Export & Reports"
])

with tab1:
    st.header("Algorithm Performance Comparison")
    
    # Overall performance metrics
    st.subheader("📊 Performance Overview")
    
    # Calculate comprehensive metrics for all algorithms
    performance_data = []
    profit_matrix = st.session_state.profit_matrix
    risk_matrix = st.session_state.risk_matrix
    constraints = st.session_state.constraints
    
    for algo_name, result in successful_results.items():
        assignment = result['assignment']
        
        # Calculate key metrics
        total_profit = sum(profit_matrix[j, assignment[j]] for j in range(len(assignment)))
        total_risk = sum(risk_matrix[j, assignment[j]] for j in range(len(assignment)))
        
        metrics = calculate_solution_metrics(assignment, profit_matrix, risk_matrix, constraints)
        
        performance_data.append({
            'Algorithm': algo_name,
            'Total Profit': total_profit,
            'Total Risk': total_risk,
            'Sharpe Ratio': metrics['sharpe_ratio'],
            'Diversification': metrics['diversification_index'],
            'Profit per Field': metrics['profit_per_field'],
            'Risk per Field': metrics['risk_per_field'],
            'Execution Time': result.get('execution_time', 0)
        })
    
    performance_df = pd.DataFrame(performance_data)
    
    # Display metrics table
    display_df = performance_df.copy()
    display_df['Total Profit'] = display_df['Total Profit'].apply(lambda x: f"${x:,.0f}")
    display_df['Total Risk'] = display_df['Total Risk'].apply(lambda x: f"{x:.3f}")
    display_df['Sharpe Ratio'] = display_df['Sharpe Ratio'].apply(lambda x: f"{x:.3f}")
    display_df['Diversification'] = display_df['Diversification'].apply(lambda x: f"{x:.3f}")
    display_df['Profit per Field'] = display_df['Profit per Field'].apply(lambda x: f"${x:,.0f}")
    display_df['Risk per Field'] = display_df['Risk per Field'].apply(lambda x: f"{x:.3f}")
    display_df['Execution Time'] = display_df['Execution Time'].apply(lambda x: f"{x:.2f}s")
    
    st.dataframe(display_df, use_container_width=True)
    
    # Performance rankings
    st.subheader("🏅 Algorithm Rankings")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        best_profit_algo = performance_df.loc[performance_df['Total Profit'].idxmax(), 'Algorithm']
        best_profit_value = performance_df['Total Profit'].max()
        st.metric(
            "🥇 Highest Profit",
            best_profit_algo,
            f"${best_profit_value:,.0f}"
        )
    
    with col2:
        best_sharpe_algo = performance_df.loc[performance_df['Sharpe Ratio'].idxmax(), 'Algorithm']
        best_sharpe_value = performance_df['Sharpe Ratio'].max()
        st.metric(
            "📊 Best Risk-Adj Return",
            best_sharpe_algo,
            f"{best_sharpe_value:.3f}"
        )
    
    with col3:
        best_div_algo = performance_df.loc[performance_df['Diversification'].idxmax(), 'Algorithm']
        best_div_value = performance_df['Diversification'].max()
        st.metric(
            "🌈 Most Diversified",
            best_div_algo,
            f"{best_div_value:.3f}"
        )
    
    with col4:
        fastest_algo = performance_df.loc[performance_df['Execution Time'].idxmin(), 'Algorithm']
        fastest_time = performance_df['Execution Time'].min()
        st.metric(
            "⚡ Fastest",
            fastest_algo,
            f"{fastest_time:.2f}s"
        )
    
    # Comparative visualizations
    st.subheader("📈 Comparative Visualizations")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Profit vs Risk scatter
        profit_risk_fig = create_profit_risk_scatter(successful_results, profit_matrix, risk_matrix)
        st.plotly_chart(profit_risk_fig, use_container_width=True)
    
    with col2:
        # Performance radar chart
        metrics_for_radar = ['Total Profit', 'Sharpe Ratio', 'Diversification']
        
        fig_radar = go.Figure()
        
        # Normalize metrics for radar chart
        for metric in metrics_for_radar:
            max_val = performance_df[metric].max()
            min_val = performance_df[metric].min()
            performance_df[f'{metric}_norm'] = (performance_df[metric] - min_val) / (max_val - min_val) if max_val != min_val else 0.5
        
        colors = ['red', 'blue', 'green', 'orange', 'purple']
        
        for i, (_, row) in enumerate(performance_df.iterrows()):
            values = [row[f'{metric}_norm'] for metric in metrics_for_radar]
            values += values[:1]  # Close the polygon
            
            fig_radar.add_trace(go.Scatterpolar(
                r=values,
                theta=metrics_for_radar + [metrics_for_radar[0]],
                fill='toself',
                name=row['Algorithm'],
                line_color=colors[i % len(colors)]
            ))
        
        fig_radar.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
            title="Algorithm Performance Radar",
            height=400
        )
        
        st.plotly_chart(fig_radar, use_container_width=True)
    
    # Detailed comparison bars
    comparison_fig = create_comparison_bar_chart(successful_results, profit_matrix, risk_matrix)
    st.plotly_chart(comparison_fig, use_container_width=True)
    
    # Statistical significance testing (simplified)
    if len(successful_results) > 1:
        st.subheader("📊 Statistical Analysis")
        
        st.markdown("""
        *Performance Differences:*
        - Profit differences show economic impact of algorithm choice
        - Risk differences indicate varying risk management approaches
        - Diversification differences reflect portfolio theory application
        """)
        
        # Create difference matrix
        algorithms = list(successful_results.keys())
        diff_data = []
        
        for i, algo1 in enumerate(algorithms):
            for j, algo2 in enumerate(algorithms):
                if i < j:  # Only upper triangle
                    profit1 = performance_df[performance_df['Algorithm'] == algo1]['Total Profit'].iloc[0]
                    profit2 = performance_df[performance_df['Algorithm'] == algo2]['Total Profit'].iloc[0]
                    profit_diff = profit1 - profit2
                    
                    risk1 = performance_df[performance_df['Algorithm'] == algo1]['Total Risk'].iloc[0]
                    risk2 = performance_df[performance_df['Algorithm'] == algo2]['Total Risk'].iloc[0]
                    risk_diff = risk1 - risk2
                    
                    diff_data.append({
                        'Comparison': f"{algo1} vs {algo2}",
                        'Profit Difference ($)': f"{profit_diff:+,.0f}",
                        'Risk Difference': f"{risk_diff:+.3f}",
                        'Better Performer': algo1 if profit_diff > 0 else algo2
                    })
        
        if diff_data:
            diff_df = pd.DataFrame(diff_data)
            st.dataframe(diff_df, use_container_width=True)

with tab2:
    st.header("Field-Level Analysis")
    
    # Algorithm selector for detailed analysis
    selected_algorithm = st.selectbox(
        "Select algorithm for detailed field analysis:",
        list(successful_results.keys()),
        key="field_analysis_algo"
    )
    
    if selected_algorithm:
        result = successful_results[selected_algorithm]
        assignment = result['assignment']
        crop_names = st.session_state.crop_database['crop_name'].tolist()
        
        # Field assignment map
        # st.subheader("🗺 Field Assignment Map")
      
        col1, col2 = st.columns(2)
        
        with col1:
            # Crop allocation pie chart
            st.subheader("🥧 Crop Allocation Distribution")
            pie_fig = create_crop_allocation_pie(assignment, st.session_state.crop_database)
            st.plotly_chart(pie_fig, use_container_width=True)
            
            # Field size vs profit scatter
            st.subheader("📏 Field Size vs Profit Analysis")
            
            field_analysis_data = []
            for i, (_, field) in enumerate(st.session_state.fields_data.iterrows()):
                crop_idx = assignment[i]
                profit = profit_matrix[i, crop_idx]
                risk = risk_matrix[i, crop_idx]
                
                field_analysis_data.append({
                    'Field ID': f"Field {field['field_id']}",
                    'Area': field['area'],
                    'Profit': profit,
                    'Risk': risk,
                    'Crop': crop_names[crop_idx],
                    'Soil Type': field['soil_type'],
                    'Profit per ha': profit / field['area']
                })
            
            field_df = pd.DataFrame(field_analysis_data)
            
            scatter_fig = px.scatter(
                field_df,
                x='Area',
                y='Profit per ha',
                size='Profit',
                color='Crop',
                hover_name='Field ID',
                title="Field Area vs Profit per Hectare",
                labels={'Profit per ha': 'Profit per Hectare ($)'}
            )
            st.plotly_chart(scatter_fig, use_container_width=True)
        
        with col2:
            # Profitability by soil type
            st.subheader("🌱 Profitability by Soil Type")
            
            soil_profit = field_df.groupby('Soil Type').agg({
                'Profit': 'sum',
                'Area': 'sum',
                'Field ID': 'count'
            }).reset_index()
            soil_profit.columns = ['Soil Type', 'Total Profit', 'Total Area', 'Field Count']
            soil_profit['Profit per ha'] = soil_profit['Total Profit'] / soil_profit['Total Area']
            
            soil_fig = px.bar(
                soil_profit,
                x='Soil Type',
                y='Profit per ha',
                title="Average Profit per Hectare by Soil Type"
            )
            st.plotly_chart(soil_fig, use_container_width=True)
            
            # Risk distribution
            st.subheader("⚠ Risk Distribution")
            
            risk_fig = px.histogram(
                field_df,
                x='Risk',
                nbins=10,
                title="Field Risk Score Distribution",
                labels={'Risk': 'Risk Score', 'count': 'Number of Fields'}
            )
            st.plotly_chart(risk_fig, use_container_width=True)
        
        # Detailed field table
        st.subheader("📋 Detailed Field Assignment Table")
        
        detailed_table = create_field_details_table(
            st.session_state.fields_data,
            assignment,
            st.session_state.crop_database,
            profit_matrix
        )
        
        # Add risk and efficiency metrics
        for i, row in detailed_table.iterrows():
            field_idx = i
            crop_idx = assignment[field_idx]
            
            detailed_table.at[i, 'Risk Score'] = f"{risk_matrix[field_idx, crop_idx]:.3f}"
            detailed_table.at[i, 'Profit per ha'] = f"${profit_matrix[field_idx, crop_idx] / st.session_state.fields_data.iloc[field_idx]['area']:,.0f}"
        
        # Make table interactive with sorting and filtering
        st.dataframe(
            detailed_table, 
            use_container_width=True,
            column_config={
                "Field ID": st.column_config.NumberColumn("Field ID", format="%d"),
                "Area (ha)": st.column_config.NumberColumn("Area (ha)", format="%.1f"),
                "Expected Profit": st.column_config.TextColumn("Expected Profit"),
                "Risk Score": st.column_config.TextColumn("Risk Score"),
                "Profit per ha": st.column_config.TextColumn("Profit per ha")
            }
        )
        
        # Field performance insights
        st.subheader("🔍 Field Performance Insights")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # Most profitable field
            most_profitable_idx = field_df['Profit'].idxmax()
            best_field = field_df.loc[most_profitable_idx]
            st.metric(
                "💰 Most Profitable Field",
                f"Field {best_field['Field ID'].split()[-1]}",
                f"${best_field['Profit']:,.0f}"
            )
        
        with col2:
            # Highest profit per hectare
            highest_efficiency_idx = field_df['Profit per ha'].idxmax()
            efficient_field = field_df.loc[highest_efficiency_idx]
            st.metric(
                "📈 Most Efficient Field",
                f"Field {efficient_field['Field ID'].split()[-1]}",
                f"${efficient_field['Profit per ha']:,.0f}/ha"
            )
        
        with col3:
            # Lowest risk field
            lowest_risk_idx = field_df['Risk'].idxmin()
            safe_field = field_df.loc[lowest_risk_idx]
            st.metric(
                "🛡 Safest Field",
                f"Field {safe_field['Field ID'].split()[-1]}",
                f"Risk: {safe_field['Risk']:.3f}"
            )

with tab3:
    st.header("Financial Analysis")
    
    # Financial overview
    st.subheader("💰 Financial Performance Overview")
    
    # Calculate financial metrics for selected algorithm
    financial_algo = st.selectbox(
        "Select algorithm for financial analysis:",
        list(successful_results.keys()),
        key="financial_analysis_algo"
    )
    
    if financial_algo:
        result = successful_results[financial_algo]
        assignment = result['assignment']
        
        # Calculate comprehensive financial metrics
        total_revenue = sum(profit_matrix[j, assignment[j]] for j in range(len(assignment)))
        
        total_costs = sum(
            st.session_state.crop_database.iloc[assignment[j]]['cost_per_ha'] * 
            st.session_state.fields_data.iloc[j]['area']
            for j in range(len(assignment))
        )
        
        net_profit = total_revenue - total_costs
        roi = (net_profit / total_costs) * 100 if total_costs > 0 else 0
        
        total_area = st.session_state.fields_data['area'].sum()
        profit_per_ha = net_profit / total_area
        
        # Financial metrics display
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("💰 Total Revenue", f"${total_revenue:,.0f}")
        with col2:
            st.metric("💸 Total Costs", f"${total_costs:,.0f}")
        with col3:
            st.metric("📊 Net Profit", f"${net_profit:,.0f}", delta=f"ROI: {roi:.1f}%")
        with col4:
            st.metric("🌾 Profit per Hectare", f"${profit_per_ha:,.0f}")
        
        # Budget utilization
        st.subheader("💳 Budget Utilization")
        
        budget_limit = st.session_state.constraints['total_budget']
        budget_used_pct = (total_costs / budget_limit) * 100
        budget_remaining = budget_limit - total_costs
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Budget utilization gauge
            gauge_fig = go.Figure(go.Indicator(
                mode = "gauge+number+delta",
                value = budget_used_pct,
                domain = {'x': [0, 1], 'y': [0, 1]},
                title = {'text': "Budget Utilization (%)"},
                delta = {'reference': 100},
                gauge = {
                    'axis': {'range': [None, 100]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 50], 'color': "lightgray"},
                        {'range': [50, 80], 'color': "gray"},
                        {'range': [80, 100], 'color': "lightcoral"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 90
                    }
                }
            ))
            
            gauge_fig.update_layout(height=300)
            st.plotly_chart(gauge_fig, use_container_width=True)
        
        with col2:
            st.markdown("### Budget Breakdown")
            st.write(f"*Total Budget:* ${budget_limit:,.0f}")
            st.write(f"*Amount Used:* ${total_costs:,.0f} ({budget_used_pct:.1f}%)")
            st.write(f"*Amount Remaining:* ${budget_remaining:,.0f}")
            
            if budget_used_pct > 100:
                st.error("⚠ Budget exceeded! Consider adjusting crop selection.")
            elif budget_used_pct > 90:
                st.warning("⚠ High budget utilization. Limited flexibility for adjustments.")
            else:
                st.success("✅ Budget utilization within acceptable range.")
        
        # Cost breakdown by crop
        st.subheader("📊 Cost and Revenue Breakdown by Crop")
        
        crop_financial_data = {}
        crop_names = st.session_state.crop_database['crop_name'].tolist()
        
        for crop_idx in range(len(crop_names)):
            crop_name = crop_names[crop_idx]
            crop_fields = [i for i, assigned_crop in enumerate(assignment) if assigned_crop == crop_idx]
            
            if crop_fields:
                crop_revenue = sum(profit_matrix[field_idx, crop_idx] for field_idx in crop_fields)
                crop_area = sum(st.session_state.fields_data.iloc[field_idx]['area'] for field_idx in crop_fields)
                crop_cost = sum(
                    st.session_state.crop_database.iloc[crop_idx]['cost_per_ha'] * 
                    st.session_state.fields_data.iloc[field_idx]['area']
                    for field_idx in crop_fields
                )
                
                crop_financial_data[crop_name] = {
                    'Revenue': crop_revenue,
                    'Cost': crop_cost,
                    'Net Profit': crop_revenue - crop_cost,
                    'Area': crop_area,
                    'Fields': len(crop_fields)
                }
        
        if crop_financial_data:
            crop_df = pd.DataFrame(crop_financial_data).T.reset_index()
            crop_df.columns = ['Crop', 'Revenue', 'Cost', 'Net Profit', 'Area', 'Fields']
            
            # Financial breakdown chart
            fig_breakdown = go.Figure()
            
            fig_breakdown.add_trace(go.Bar(
                name='Revenue',
                x=crop_df['Crop'],
                y=crop_df['Revenue'],
                marker_color='green'
            ))
            
            fig_breakdown.add_trace(go.Bar(
                name='Cost',
                x=crop_df['Crop'],
                y=crop_df['Cost'],
                marker_color='red'
            ))
            
            fig_breakdown.update_layout(
                title='Revenue vs Cost by Crop',
                xaxis_title='Crop',
                yaxis_title='Amount ($)',
                barmode='group'
            )
            
            st.plotly_chart(fig_breakdown, use_container_width=True)
            
            # Display financial table
            display_crop_df = crop_df.copy()
            display_crop_df['Revenue'] = display_crop_df['Revenue'].apply(lambda x: f"${x:,.0f}")
            display_crop_df['Cost'] = display_crop_df['Cost'].apply(lambda x: f"${x:,.0f}")
            display_crop_df['Net Profit'] = display_crop_df['Net Profit'].apply(lambda x: f"${x:,.0f}")
            display_crop_df['Area'] = display_crop_df['Area'].apply(lambda x: f"{x:.1f} ha")
            
            st.dataframe(display_crop_df, use_container_width=True)
        
        # Investment analysis
        st.subheader("📈 Investment Analysis")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # ROI by crop
            if crop_financial_data:
                roi_data = []
                for crop, data in crop_financial_data.items():
                    crop_roi = (data['Net Profit'] / data['Cost']) * 100 if data['Cost'] > 0 else 0
                    roi_data.append({'Crop': crop, 'ROI': crop_roi})
                
                roi_df = pd.DataFrame(roi_data)
                
                roi_fig = px.bar(
                    roi_df,
                    x='Crop',
                    y='ROI',
                    title='Return on Investment by Crop (%)',
                    color='ROI',
                    color_continuous_scale='RdYlGn'
                )
                roi_fig.update_layout(xaxis_tickangle=-45)
                st.plotly_chart(roi_fig, use_container_width=True)
        
        with col2:
            # Payback period analysis
            if crop_financial_data:
                payback_data = []
                for crop, data in crop_financial_data.items():
                    annual_profit = data['Net Profit']  # Assuming annual data
                    payback_years = data['Cost'] / annual_profit if annual_profit > 0 else float('inf')
                    payback_years = min(payback_years, 10)  # Cap for visualization
                    payback_data.append({'Crop': crop, 'Payback Years': payback_years})
                
                payback_df = pd.DataFrame(payback_data)
                
                payback_fig = px.bar(
                    payback_df,
                    x='Crop',
                    y='Payback Years',
                    title='Investment Payback Period by Crop',
                    color='Payback Years',
                    color_continuous_scale='RdYlGn_r'
                )
                payback_fig.update_layout(xaxis_tickangle=-45)
                st.plotly_chart(payback_fig, use_container_width=True)

with tab4:
    st.header("Sensitivity Analysis")
    
    st.markdown("""
    Analyze how changes in key parameters affect optimization results.
    This helps understand the robustness of solutions and identify critical factors.
    """)
    
    # Parameter sensitivity selection
    sensitivity_algo = st.selectbox(
        "Select algorithm for sensitivity analysis:",
        list(successful_results.keys()),
        key="sensitivity_analysis_algo"
    )
    
    if sensitivity_algo:
        base_result = successful_results[sensitivity_algo]
        base_assignment = base_result['assignment']
        
        # Base metrics
        base_profit = sum(profit_matrix[j, base_assignment[j]] for j in range(len(base_assignment)))
        base_risk = sum(risk_matrix[j, base_assignment[j]] for j in range(len(base_assignment)))
        
        st.subheader("🎛 Parameter Sensitivity Analysis")
        
        # Sensitivity parameters
        col1, col2 = st.columns(2)
        
        with col1:
            param_to_vary = st.selectbox(
                "Parameter to vary:",
                ["Crop Prices", "Crop Costs", "Risk Factors", "Water Requirements", "Yield Estimates"],
                key="sensitivity_param"
            )
            
            variation_range = st.slider(
                "Variation Range (%)",
                5, 50, 20, 5,
                help="How much to vary the parameter (±%)"
            )
        
        with col2:
            num_scenarios = st.slider(
                "Number of Scenarios",
                5, 20, 10, 1,
                help="Number of sensitivity scenarios to generate"
            )
            
            confidence_level = st.slider(
                "Confidence Level (%)",
                90, 99, 95, 1,
                help="Confidence level for sensitivity bounds"
            )
        
        if st.button("🔬 Run Sensitivity Analysis", type="primary"):
            with st.spinner("Running sensitivity analysis..."):
                # Generate parameter variations
                variation_pct = variation_range / 100
                scenarios = np.linspace(1 - variation_pct, 1 + variation_pct, num_scenarios)
                
                sensitivity_results = []
                
                for i, multiplier in enumerate(scenarios):
                    # Create modified matrices based on selected parameter
                    modified_profit = profit_matrix.copy()
                    modified_risk = risk_matrix.copy()
                    
                    if param_to_vary == "Crop Prices":
                        modified_profit *= multiplier
                    elif param_to_vary == "Crop Costs":
                        # Cost affects profit inversely
                        cost_adjustment = (multiplier - 1) * 0.5  # Dampen cost impact
                        modified_profit *= (1 - cost_adjustment)
                    elif param_to_vary == "Risk Factors":
                        modified_risk *= multiplier
                    elif param_to_vary == "Water Requirements":
                        # Simulate water stress affecting both profit and risk
                        water_stress = (multiplier - 1) * 0.3
                        modified_profit *= (1 - water_stress)
                        modified_risk *= (1 + water_stress)
                    elif param_to_vary == "Yield Estimates":
                        modified_profit *= multiplier
                    
                    # Calculate metrics for this scenario
                    scenario_profit = sum(modified_profit[j, base_assignment[j]] for j in range(len(base_assignment)))
                    scenario_risk = sum(modified_risk[j, base_assignment[j]] for j in range(len(base_assignment)))
                    scenario_sharpe = scenario_profit / (scenario_risk + 1e-10)
                    
                    sensitivity_results.append({
                        'Scenario': i + 1,
                        'Parameter Multiplier': multiplier,
                        'Total Profit': scenario_profit,
                        'Total Risk': scenario_risk,
                        'Sharpe Ratio': scenario_sharpe,
                        'Profit Change (%)': ((scenario_profit - base_profit) / base_profit) * 100,
                        'Risk Change (%)': ((scenario_risk - base_risk) / base_risk) * 100
                    })
                
                sensitivity_df = pd.DataFrame(sensitivity_results)
                
                # Visualize sensitivity results
                col1, col2 = st.columns(2)
                
                with col1:
                    # Profit sensitivity
                    profit_fig = px.line(
                        sensitivity_df,
                        x='Parameter Multiplier',
                        y='Profit Change (%)',
                        title=f'Profit Sensitivity to {param_to_vary}',
                        markers=True
                    )
                    profit_fig.add_hline(y=0, line_dash="dash", line_color="gray")
                    st.plotly_chart(profit_fig, use_container_width=True)
                
                with col2:
                    # Risk sensitivity
                    risk_fig = px.line(
                        sensitivity_df,
                        x='Parameter Multiplier',
                        y='Risk Change (%)',
                        title=f'Risk Sensitivity to {param_to_vary}',
                        markers=True,
                        color_discrete_sequence=['red']
                    )
                    risk_fig.add_hline(y=0, line_dash="dash", line_color="gray")
                    st.plotly_chart(risk_fig, use_container_width=True)
                
                # Combined sensitivity plot
                fig_combined = go.Figure()
                
                fig_combined.add_trace(go.Scatter(
                    x=sensitivity_df['Parameter Multiplier'],
                    y=sensitivity_df['Profit Change (%)'],
                    mode='lines+markers',
                    name='Profit Change',
                    line=dict(color='green')
                ))
                
                fig_combined.add_trace(go.Scatter(
                    x=sensitivity_df['Parameter Multiplier'],
                    y=sensitivity_df['Risk Change (%)'],
                    mode='lines+markers',
                    name='Risk Change',
                    line=dict(color='red')
                ))
                
                fig_combined.add_hline(y=0, line_dash="dash", line_color="gray")
                fig_combined.update_layout(
                    title=f'Combined Sensitivity Analysis: {param_to_vary}',
                    xaxis_title='Parameter Multiplier',
                    yaxis_title='Change (%)',
                    height=400
                )
                
                st.plotly_chart(fig_combined, use_container_width=True)
                
                # Sensitivity statistics
                st.subheader("📊 Sensitivity Statistics")
                
                profit_elasticity = sensitivity_df['Profit Change (%)'].std()
                risk_elasticity = sensitivity_df['Risk Change (%)'].std()
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric(
                        "Profit Volatility",
                        f"{profit_elasticity:.1f}%",
                        help="Standard deviation of profit changes"
                    )
                
                with col2:
                    st.metric(
                        "Risk Volatility", 
                        f"{risk_elasticity:.1f}%",
                        help="Standard deviation of risk changes"
                    )
                
                with col3:
                    max_profit_loss = sensitivity_df['Profit Change (%)'].min()
                    st.metric(
                        "Max Profit Loss",
                        f"{max_profit_loss:.1f}%",
                        delta=None
                    )
                
                with col4:
                    max_risk_increase = sensitivity_df['Risk Change (%)'].max()
                    st.metric(
                        "Max Risk Increase",
                        f"{max_risk_increase:.1f}%",
                        delta=None
                    )
                
                # Robustness assessment
                st.subheader("🛡 Solution Robustness Assessment")
                
                if profit_elasticity < 10:
                    robustness_color = "green"
                    robustness_text = "High - Solution is robust to parameter changes"
                elif profit_elasticity < 20:
                    robustness_color = "orange"
                    robustness_text = "Medium - Solution has moderate sensitivity"
                else:
                    robustness_color = "red"
                    robustness_text = "Low - Solution is highly sensitive to changes"
                
                st.markdown(f"*Robustness Level:* :{robustness_color}[{robustness_text}]")
                
                # Display sensitivity table
                st.subheader("📋 Detailed Sensitivity Results")
                
                display_sensitivity = sensitivity_df.copy()
                display_sensitivity['Total Profit'] = display_sensitivity['Total Profit'].apply(lambda x: f"${x:,.0f}")
                display_sensitivity['Total Risk'] = display_sensitivity['Total Risk'].apply(lambda x: f"{x:.3f}")
                display_sensitivity['Sharpe Ratio'] = display_sensitivity['Sharpe Ratio'].apply(lambda x: f"{x:.3f}")
                display_sensitivity['Profit Change (%)'] = display_sensitivity['Profit Change (%)'].apply(lambda x: f"{x:+.1f}%")
                display_sensitivity['Risk Change (%)'] = display_sensitivity['Risk Change (%)'].apply(lambda x: f"{x:+.1f}%")
                
                st.dataframe(display_sensitivity, use_container_width=True)

with tab5:
    st.header("Export & Reports")
    
    st.markdown("Generate comprehensive reports and export optimization results in various formats.")
    
    # Report generation options
    st.subheader("📋 Report Generation")
    
    report_algorithm = st.selectbox(
        "Select algorithm for report generation:",
        list(successful_results.keys()),
        key="report_algo"
    )
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Report Components")
        
        report_components = {
            'executive_summary': st.checkbox("Executive Summary", value=True),
            'performance_comparison': st.checkbox("Algorithm Performance Comparison", value=True),
            'field_assignments': st.checkbox("Detailed Field Assignments", value=True),
            'financial_analysis': st.checkbox("Financial Analysis", value=True),
            'risk_assessment': st.checkbox("Risk Assessment", value=True),
            'visualizations': st.checkbox("Charts and Visualizations", value=True),
            'recommendations': st.checkbox("Recommendations", value=True)
        }
    
    with col2:
        st.subheader("📁 Export Formats")
        
        export_formats = {
            'csv': st.checkbox("CSV Data Files", value=True),
            'json': st.checkbox("JSON Results", value=False),
            'pdf_report': st.checkbox("PDF Report", value=False),
            'excel': st.checkbox("Excel Workbook", value=False)
        }
    
    if st.button("📄 Generate Report", type="primary"):
        if report_algorithm:
            result = successful_results[report_algorithm]
            assignment = result['assignment']
            
            # Generate executive summary
            if report_components['executive_summary']:
                st.subheader("📋 Executive Summary")
                
                total_profit = sum(profit_matrix[j, assignment[j]] for j in range(len(assignment)))
                total_risk = sum(risk_matrix[j, assignment[j]] for j in range(len(assignment)))
                total_area = st.session_state.fields_data['area'].sum()
                
                crop_counts = np.bincount(assignment, minlength=len(st.session_state.crop_database))
                dominant_crop_idx = np.argmax(crop_counts)
                dominant_crop = st.session_state.crop_database.iloc[dominant_crop_idx]['crop_name']
                diversification_score = -sum((count/len(assignment)) * np.log(count/len(assignment) + 1e-10) 
                                            for count in crop_counts if count > 0)
                
                summary_text = f"""
                *Optimization Results Summary for {report_algorithm}*
                
                - *Total Expected Profit:* ${total_profit:,.0f}
                - *Total Farm Area:* {total_area:.1f} hectares
                - *Profit per Hectare:* ${total_profit/total_area:,.0f}
                - *Overall Risk Score:* {total_risk:.3f}
                - *Risk-Adjusted Return:* {total_profit/(total_risk + 1e-10):,.0f}
                - *Number of Fields:* {len(assignment)}
                - *Number of Crops Used:* {np.sum(crop_counts > 0)}
                - *Most Allocated Crop:* {dominant_crop} ({(crop_counts[dominant_crop_idx]/len(assignment)*100):.1f}% of fields)
                - *Diversification Score:* {diversification_score:.3f}
                - *Algorithm Execution Time:* {result.get('execution_time', 0):.2f} seconds
                """
                
                st.markdown(summary_text)
            
            # Generate detailed data exports
            if export_formats['csv']:
                st.subheader("📁 CSV Data Export")
                
                # Prepare field assignment data
                field_results = []
                crop_names = st.session_state.crop_database['crop_name'].tolist()
                
                for i, (_, field) in enumerate(st.session_state.fields_data.iterrows()):
                    crop_idx = assignment[i]
                    crop_name = crop_names[crop_idx]
                    
                    field_results.append({
                        'field_id': field['field_id'],
                        'area_ha': field['area'],
                       
                        'soil_type': field['soil_type'],
                        'irrigation_available': field['irrigation_available'],
                        'assigned_crop': crop_name,
                        'expected_profit': profit_matrix[i, crop_idx],
                        'risk_score': risk_matrix[i, crop_idx],
                        'profit_per_ha': profit_matrix[i, crop_idx] / field['area']
                    })
                
                field_results_df = pd.DataFrame(field_results)
                
                col1, col2 = st.columns(2)
                
                with col1:
                    csv_data = field_results_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Field Assignments",
                        data=csv_data,
                        file_name=f"{report_algorithm}_field_assignments.csv",
                        mime="text/csv"
                    )
                
                with col2:
                    # Performance summary CSV
                    performance_summary = pd.DataFrame([{
                        'algorithm': report_algorithm,
                        'total_profit': total_profit,
                        'total_risk': total_risk,
                        'sharpe_ratio': total_profit / (total_risk + 1e-10),
                        'diversification_score': diversification_score,
                        'execution_time': result.get('execution_time', 0),
                        'num_fields': len(assignment),
                        'num_crops_used': np.sum(crop_counts > 0)
                    }])
                    
                    summary_csv = performance_summary.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Performance Summary",
                        data=summary_csv,
                        file_name=f"{report_algorithm}_performance_summary.csv",
                        mime="text/csv"
                    )
            
            # JSON export
            if export_formats['json']:
                st.subheader("📁 JSON Data Export")
                
                json_data = {
                    'algorithm': report_algorithm,
                    'timestamp': pd.Timestamp.now().isoformat(),
                    'results': {
                        'assignment': assignment.tolist(),
                        'total_profit': float(total_profit),
                        'total_risk': float(total_risk),
                        'execution_time': result.get('execution_time', 0)
                    },
                    'field_details': field_results,
                    'algorithm_parameters': st.session_state.optimization_params if 'optimization_params' in st.session_state else {},
                    'constraints': st.session_state.constraints
                }
                
                import json
                json_string = json.dumps(json_data, indent=2)
                
                st.download_button(
                    label="📥 Download JSON Results",
                    data=json_string,
                    file_name=f"{report_algorithm}_complete_results.json",
                    mime="application/json"
                )
            
            # Recommendations
            if report_components['recommendations']:
                st.subheader("💡 Optimization Recommendations")
                
                recommendations = []
                
                # Budget utilization recommendation
                total_costs = sum(
                    st.session_state.crop_database.iloc[assignment[j]]['cost_per_ha'] * 
                    st.session_state.fields_data.iloc[j]['area']
                    for j in range(len(assignment))
                )
                budget_utilization = (total_costs / st.session_state.constraints['total_budget']) * 100
                
                if budget_utilization < 70:
                    recommendations.append(
                        "💰 *Budget Optimization:* Current budget utilization is only "
                        f"{budget_utilization:.1f}%. Consider investing in higher-value crops or "
                        "expanding cultivation area to maximize returns."
                    )
                elif budget_utilization > 95:
                    recommendations.append(
                        "⚠ *Budget Risk:* High budget utilization ({budget_utilization:.1f}%) "
                        "leaves little room for unexpected costs. Consider maintaining a safety buffer."
                    )
                
                # Diversification recommendation
                if diversification_score < 1.0:
                    recommendations.append(
                        f"🌈 *Diversification:* Current diversification score is {diversification_score:.2f}. "
                        "Consider increasing crop variety to reduce portfolio risk and improve resilience."
                    )
                
                # Risk management recommendation
                avg_risk = total_risk / len(assignment)
                if avg_risk > 0.3:
                    recommendations.append(
                        f"⚠ *Risk Management:* Average field risk is {avg_risk:.3f}. "
                        "Consider including more low-risk crops or improving field conditions "
                        "(irrigation, soil quality) to reduce overall risk."
                    )
                
                # Algorithm performance recommendation
                if len(successful_results) > 1:
                    best_algo = max(successful_results.keys(), 
                                  key=lambda x: sum(profit_matrix[j, successful_results[x]['assignment'][j]] 
                                                  for j in range(len(successful_results[x]['assignment']))))
                    if best_algo != report_algorithm:
                        best_profit = sum(profit_matrix[j, successful_results[best_algo]['assignment'][j]] 
                                        for j in range(len(successful_results[best_algo]['assignment'])))
                        profit_difference = best_profit - total_profit
                        recommendations.append(
                            f"🔄 *Algorithm Selection:* {best_algo} achieved ${profit_difference:,.0f} "
                            f"higher profit than {report_algorithm}. Consider using {best_algo} "
                            "for optimal results."
                        )
                
                # Display recommendations
                for i, rec in enumerate(recommendations, 1):
                    st.markdown(f"{i}. {rec}")
                
                if not recommendations:
                    st.success("🎉 *Excellent Results!* The current optimization appears well-balanced across all key metrics.")
    
    # Quick export buttons
    st.subheader("🚀 Quick Export")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("📊 Export All Results"):
            # Create comprehensive export
            all_results_data = []
            for algo, result in successful_results.items():
                assignment = result['assignment']
                total_profit = sum(profit_matrix[j, assignment[j]] for j in range(len(assignment)))
                total_risk = sum(risk_matrix[j, assignment[j]] for j in range(len(assignment)))
                
                all_results_data.append({
                    'Algorithm': algo,
                    'Total_Profit': total_profit,
                    'Total_Risk': total_risk,
                    'Execution_Time': result.get('execution_time', 0)
                })
            
            all_results_df = pd.DataFrame(all_results_data)
            csv_all = all_results_df.to_csv(index=False)
            
            st.download_button(
                label="⬇ Download All Results",
                data=csv_all,
                file_name="all_optimization_results.csv",
                mime="text/csv",
                key="export_all"
            )
    
    with col2:
        if st.button("🗺 Export Field Maps"):
            st.info("🚧 Map export feature coming soon!")
    
    with col3:
        if st.button("📈 Export Charts"):
            st.info("🚧 Chart export feature coming soon!")
    
    with col4:
        if st.button("📝 Generate Full Report"):
            st.info("🚧 Full PDF report generation coming soon!")

# Footer with analysis summary
st.markdown("---")
st.markdown("### 📊 Analysis Complete")

if successful_results:
    best_algorithm = max(successful_results.keys(), 
                        key=lambda x: sum(profit_matrix[j, successful_results[x]['assignment'][j]] 
                                        for j in range(len(successful_results[x]['assignment']))))
    
    st.success(f"✅ *Best Performing Algorithm:* {best_algorithm}")
    st.info("💡 Use the tabs above to explore detailed analysis, comparisons, and export options.")
else:
    st.error("❌ No successful optimization results to analyze.")