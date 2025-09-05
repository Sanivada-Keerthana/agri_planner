import streamlit as st
import pandas as pd
import numpy as np
import time
from utils.optimization import (
    MockQAOAOptimizer, GreedyOptimizer, QAOAOptimizer,
    run_optimization_comparison, calculate_solution_metrics
)
from utils.crop_data import calculate_adjusted_profit, calculate_field_crop_compatibility
from utils.visualizations import (
    create_profit_risk_scatter, create_comparison_bar_chart,
    create_convergence_plot
)
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(page_title="Optimization", page_icon="⚡", layout="wide")

st.title("⚡ Crop Optimization with QAOA")
st.markdown("Run quantum-inspired and classical optimization algorithms to find optimal crop assignments.")

# Check prerequisites
fields_available = 'fields_data' in st.session_state and not st.session_state.fields_data.empty
crops_available = 'crop_database' in st.session_state and not st.session_state.crop_database.empty
constraints_available = 'constraints' in st.session_state

if not all([fields_available, crops_available, constraints_available]):
    st.error("⚠ Please complete field configuration, crop database, and constraints before optimization.")
    st.stop()

# Initialize optimization results
if 'optimization_results' not in st.session_state:
    st.session_state.optimization_results = None
if 'comparison_results' not in st.session_state:
    st.session_state.comparison_results = None

# Optimization configuration
st.header("🎛 Optimization Configuration")

tab1, tab2, tab3 = st.tabs(["Algorithm Settings", "Run Optimization", "Results Analysis"])

with tab1:
    st.subheader("Algorithm Parameters")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("QAOA Settings")
        
        p_layers = st.slider("QAOA Layers (p)", 1, 5, 3, 1,
                            help="Number of QAOA layers (more layers = better approximation, slower computation)")
        
        max_iterations = st.slider("Maximum Iterations", 20, 200, 100, 10,
                                  help="Maximum number of classical optimization iterations")
        
        qaoa_method = st.selectbox("Classical Optimizer", 
                                  ["COBYLA", "L-BFGS-B", "SLSQP"],
                                  help="Classical optimizer for QAOA parameter optimization")
        
        # Penalty weights for constraint violations
        st.subheader("Constraint Penalty Weights")
        
        penalty_one_crop = st.slider("One Crop Per Field", 100, 10000, 1000, 100,
                                    help="Penalty for violating one crop per field constraint")
        
        penalty_budget = st.slider("Budget Constraint", 10, 1000, 100, 10,
                                  help="Penalty for exceeding budget constraint")
        
        penalty_irrigation = st.slider("Irrigation Constraint", 10, 1000, 100, 10,
                                      help="Penalty for exceeding irrigation capacity")

    
    with col2:
        st.subheader("Problem Formulation")
        
        risk_aversion = st.slider("Risk Aversion Factor", 0.0, 2.0, 0.5, 0.1,
                                 help="Weight given to risk in objective function (0 = risk neutral)")
        
        diversification_weight = st.slider("Diversification Weight", 0.0, 1.0, 0.2, 0.05,
                                          help="Weight given to crop diversification bonus")
        
        sustainability_weight = st.slider("Sustainability Weight", 0.0, 1.0, 0.1, 0.05,
                                         help="Weight given to environmental sustainability")
        
        # Objective function composition
        st.subheader("Objective Function Composition")
        
        profit_weight = st.slider("Profit Weight", 0.1, 1.0, 1.0, 0.05)
        risk_weight = st.slider("Risk Weight", 0.0, 1.0, risk_aversion, 0.05)
        constraint_weight = st.slider("Constraint Penalty Weight", 0.1, 2.0, 1.0, 0.1)
        
        # Display objective function
        st.markdown(f"""
        *Objective Function:*
        
        Maximize: {profit_weight:.2f} × Profit 
                 - {risk_weight:.2f} × Risk 
                 + {diversification_weight:.2f} × Diversification
                 + {sustainability_weight:.2f} × Sustainability
                 - {constraint_weight:.2f} × Constraint_Penalties
        
        """)
    
    # Store optimization parameters
    optimization_params = {
        'qaoa': {
            'p_layers': p_layers,
            'max_iter': max_iterations,
            'method': qaoa_method
        },
        'penalties': {
            'one_crop_per_field': penalty_one_crop,
            'budget': penalty_budget,
            'irrigation': penalty_irrigation,
            
        },
        'weights': {
            'profit': profit_weight,
            'risk': risk_weight,
            'diversification': diversification_weight,
            'sustainability': sustainability_weight,
            'constraints': constraint_weight
        }
    }

with tab2:
    st.subheader("Run Optimization Algorithms")
    
    # Problem size information
    n_fields = len(st.session_state.fields_data)
    n_crops = len(st.session_state.crop_database)
    problem_size = n_fields * n_crops
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Number of Fields", n_fields)
    with col2:
        st.metric("Number of Crops", n_crops)
    with col3:
        st.metric("Problem Variables", problem_size)
    
    if problem_size > 100:
        st.warning(f"⚠ Large problem size ({problem_size} variables). Optimization may take longer.")
    
    # Calculate profit and risk matrices
    if st.button("🔥 Prepare Optimization Data", type="primary"):
        with st.spinner("Calculating profit and risk matrices..."):
            # Calculate field-crop profit matrix
            
            adjusted_profits = calculate_adjusted_profit(
                st.session_state.crop_database, 
                st.session_state.fields_data
            )
            
            # Convert to matrix format
            profit_matrix = np.zeros((n_fields, n_crops))
            risk_matrix = np.zeros((n_fields, n_crops))
            
            crop_names = st.session_state.crop_database['crop_name'].tolist()
            
            for i, crop_name in enumerate(crop_names):
                profit_matrix[:, i] = adjusted_profits[crop_name]
                
                # Risk matrix based on crop risk factors and field characteristics
                crop_risk = st.session_state.crop_database.iloc[i]['risk_factor']
                
                for j, (_, field) in enumerate(st.session_state.fields_data.iterrows()):
                    # Adjust risk based on field characteristics
                    field_risk_factor = 1.0
                    
                    # Higher risk for fields without irrigation
                    if not field['irrigation_available']:
                        field_risk_factor *= 1.3
                    
                    # Soil compatibility affects risk
                    crop_soil_pref = st.session_state.crop_database.iloc[i]['soil_preference']
                    if field['soil_type'] != crop_soil_pref:
                        field_risk_factor *= 1.2
                    
                    risk_matrix[j, i] = crop_risk * field_risk_factor
            
            # Store matrices in session state
            st.session_state.profit_matrix = profit_matrix
            st.session_state.risk_matrix = risk_matrix
            st.session_state.optimization_params = optimization_params
            
        st.success("✅ Optimization data prepared!")
        
        # Display profit matrix preview
        st.subheader("Profit Matrix Preview")
        profit_df = pd.DataFrame(
            profit_matrix[:5, :],  # Show first 5 fields
            columns=crop_names,
            index=[f"Field {i+1}" for i in range(min(5, n_fields))]
        )
        st.dataframe(profit_df.round(0), use_container_width=True)
    
    # Run optimization
    if 'profit_matrix' in st.session_state:
        st.subheader("Execute Optimization")
        
        # Algorithm selection
        algorithms_to_run = st.multiselect(
            "Select algorithms to run:",
            ["QAOA simulator","QAOA" ,"Greedy"],
            default=["QAOA simulator","QAOA", "Greedy"]
        )
        
        if st.button("🚀 Run Selected Algorithms", type="primary"):
            if not algorithms_to_run:
                st.error("Please select at least one algorithm to run.")
            else:
                results = {}
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Create columns for real-time updates
                result_cols = st.columns(len(algorithms_to_run))
                
                for i, algorithm in enumerate(algorithms_to_run):
                    status_text.text(f"Running {algorithm}...")
                    progress_bar.progress((i) / len(algorithms_to_run))
                    
                    start_time = time.time()
                    
                    try:
                        if algorithm == "QAOA":
                            qaoa = QAOAOptimizer(
                                p_layers=optimization_params['qaoa']['p_layers'],
                                max_iter=optimization_params['qaoa']['max_iter']
                            )
                            result = qaoa.optimize(
                                st.session_state.profit_matrix,
                                st.session_state.constraints,
                                optimization_params['penalties']
                            )
                        elif algorithm == "QAOA simulator":
                            qaoa = MockQAOAOptimizer(
                                p_layers=optimization_params['qaoa']['p_layers'],
                                max_iter=optimization_params['qaoa']['max_iter']
                            )
                            result = qaoa.optimize(
                                st.session_state.profit_matrix,
                                st.session_state.constraints,
                                optimization_params['penalties']
                            )
                        
                        elif algorithm == "Greedy":
                            greedy = GreedyOptimizer()
                            result = greedy.optimize(
                                st.session_state.profit_matrix,
                                st.session_state.constraints,
                                optimization_params['penalties']
                            )
                        
                    
                        execution_time = time.time() - start_time
                        result['execution_time'] = execution_time
                        result['algorithm'] = algorithm
                        
                        results[algorithm] = result
                        
                        # Real-time update
                        with result_cols[i]:
                            st.success(f"✅ {algorithm}")
                            st.write(f"Time: {execution_time:.2f}s")
                            if 'assignment' in result:
                                total_profit = sum(st.session_state.profit_matrix[j, result['assignment'][j]] 
                                                 for j in range(len(result['assignment'])))
                                st.write(f"Profit: ${total_profit:,.0f}")
                    
                    except Exception as e:
                        results[algorithm] = {'error': str(e), 'algorithm': algorithm}
                        with result_cols[i]:
                            st.error(f"❌ {algorithm}")
                            st.write(f"Error: {str(e)[:50]}...")
                
                progress_bar.progress(1.0)
                status_text.text("Optimization complete!")
                
                # Store results
                st.session_state.optimization_results = results
                st.session_state.comparison_results = results
                
                st.success(f"🎉 Optimization completed! {len([r for r in results.values() if 'error' not in r])} algorithms succeeded.")

with tab3:
    st.subheader("Results Analysis")
    
    if st.session_state.optimization_results is None:
        st.info("Run optimization first to see results analysis.")
    else:
        results = st.session_state.optimization_results
        
        # Filter successful results
        successful_results = {k: v for k, v in results.items() if 'assignment' in v}
        
        if not successful_results:
            st.error("No algorithms produced valid results.")
        else:
            # Results summary
            st.subheader("📊 Results Summary")
            # ... your summary and charts remain unchanged ...
            
            st.subheader("🎯 Detailed Solution Analysis")
            selected_algo = st.selectbox(
                "Select algorithm for detailed analysis:",
                list(successful_results.keys())
            )
            
            if selected_algo:
                result = successful_results[selected_algo]
                assignment = result['assignment']
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Field-to-Crop Assignment Table (no map)
                    st.subheader("Field-to-Crop Assignment Table")
                    crop_names = st.session_state.crop_database['crop_name'].tolist()
                    assignment_details = []
                    for i, (_, field) in enumerate(st.session_state.fields_data.iterrows()):
                        crop_idx = assignment[i]
                        crop_name = crop_names[crop_idx]
                        assignment_details.append({
                            'Field ID': field['field_id'],
                            'District': field.get('district', ''),
                            'Area (ha)': field['area'],
                            'Assigned Crop': crop_name,
                            'Soil Type': field.get('soil_type', ''),
                            'Irrigation': '✅' if field.get('irrigation_available', False) else '❌'
                        })
                    assignment_df = pd.DataFrame(assignment_details)
                    st.dataframe(assignment_df, use_container_width=True)
                
                with col2:
                    # Crop allocation pie chart (remains unchanged)
                    st.subheader("Crop Allocation Distribution")
                    crop_names = st.session_state.crop_database['crop_name'].tolist()
                    crop_counts = pd.Series([crop_names[idx] for idx in assignment]).value_counts()
                    pie_fig = px.pie(
                        names=crop_counts.index,
                        values=crop_counts.values,
                        title="Crop Distribution Across Fields"
                    )
                    st.plotly_chart(pie_fig, use_container_width=True)
                
                # Field-by-field breakdown (if you want more details, can keep or merge with assignment table above)
                st.subheader("Field-by-Field Assignment (Details)")
                detailed_assignment = []
                for i, (_, field) in enumerate(st.session_state.fields_data.iterrows()):
                    crop_idx = assignment[i]
                    crop_name = crop_names[crop_idx]
                    profit = st.session_state.profit_matrix[i, crop_idx]
                    risk = st.session_state.risk_matrix[i, crop_idx]
                    detailed_assignment.append({
                        'Field ID': field['field_id'],
                        'District': field.get('district', ''),
                        'Area (ha)': field['area'],
                        'Assigned Crop': crop_name,
                        'Expected Profit ($)': f"{profit:,.0f}",
                        'Risk Score': f"{risk:.3f}",
                        'Profit per ha': f"{profit/field['area']:,.0f}",
                        'Irrigation': '✅' if field.get('irrigation_available', False) else '❌'
                    })
                detailed_df = pd.DataFrame(detailed_assignment)
                st.dataframe(detailed_df, use_container_width=True)
                
                # Constraint satisfaction check (remains unchanged)
                st.subheader("Constraint Satisfaction Analysis")
                constraint_checks = []
                total_cost = sum(
                    st.session_state.crop_database.iloc[assignment[i]]['cost_per_ha'] * 
                    st.session_state.fields_data.iloc[i]['area']
                    for i in range(len(assignment))
                )
                budget_satisfied = total_cost <= st.session_state.constraints['total_budget']
                constraint_checks.append({
                    'Constraint': 'Total Budget',
                    'Required': f"≤ ${st.session_state.constraints['total_budget']:,.0f}",
                    'Actual': f"${total_cost:,.0f}",
                    'Status': '✅ Satisfied' if budget_satisfied else '❌ Violated'
                })
                total_water = sum(
                    st.session_state.crop_database.iloc[assignment[i]]['water_requirement'] * 
                    st.session_state.fields_data.iloc[i]['area']
                    for i in range(len(assignment))
                )
                irrigation_satisfied = total_water <= st.session_state.constraints['irrigation_capacity']
                constraint_checks.append({
                    'Constraint': 'Irrigation Capacity',
                    'Required': f"≤ {st.session_state.constraints['irrigation_capacity']:,.0f} mm·ha",
                    'Actual': f"{total_water:,.0f} mm·ha",
                    'Status': '✅ Satisfied' if irrigation_satisfied else '❌ Violated'
                })
                crop_counts = pd.Series([crop_names[idx] for idx in assignment]).value_counts()
                max_crop_ratio = max(crop_counts) / len(assignment)
                diversification_satisfied = max_crop_ratio <= st.session_state.constraints['max_same_crop_ratio']
                constraint_checks.append({
                    'Constraint': 'Max Same Crop Ratio',
                    'Required': f"≤ {st.session_state.constraints['max_same_crop_ratio']*100:.0f}%",
                    'Actual': f"{max_crop_ratio*100:.0f}%",
                    'Status': '✅ Satisfied' if diversification_satisfied else '❌ Violated'
                })
                constraint_df = pd.DataFrame(constraint_checks)
                st.dataframe(constraint_df, use_container_width=True)
                
                # Export results (remains unchanged)
                st.subheader("Export Results")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Export Assignment CSV"):
                        csv_data = detailed_df.to_csv(index=False)
                        st.download_button(
                            label="Download Assignment",
                            data=csv_data,
                            file_name=f"{selected_algo}_assignment.csv",
                            mime="text/csv"
                        )
                with col2:
                    if st.button("Export Full Results"):
                        full_results = {
                            'algorithm': selected_algo,
                            'assignment': assignment,
                            'total_profit': sum(st.session_state.profit_matrix[j, assignment[j]] for j in range(len(assignment))),
                            'total_risk': sum(st.session_state.risk_matrix[j, assignment[j]] for j in range(len(assignment))),
                            'constraint_satisfaction': constraint_checks,
                            'field_details': detailed_assignment
                        }
                        st.download_button(
                            label="Download Full Results",
                            data=str(full_results),
                            file_name=f"{selected_algo}_full_results.json",
                            mime="application/json"
                        )
            
            # summary_data = []
            # for algo, result in successful_results.items():
            #     assignment = result['assignment']
            #     total_profit = sum(st.session_state.profit_matrix[j, assignment[j]] 
            #                      for j in range(len(assignment)))
            #     total_risk = sum(st.session_state.risk_matrix[j, assignment[j]] 
            #                    for j in range(len(assignment)))
                
            #     metrics = calculate_solution_metrics(
            #         assignment, 
            #         st.session_state.profit_matrix,
            #         st.session_state.risk_matrix,
            #         st.session_state.constraints
            #     )
                
            #     summary_data.append({
            #         'Algorithm': algo,
            #         'Total Profit ($)': f"{total_profit:,.0f}",
            #         'Total Risk': f"{total_risk:.3f}",
            #         'Sharpe Ratio': f"{metrics['sharpe_ratio']:.3f}",
            #         'Diversification': f"{metrics['diversification_index']:.3f}",
            #         'Execution Time (s)': f"{result.get('execution_time', 0):.2f}"
            #     })
            
            # summary_df = pd.DataFrame(summary_data)
            # st.dataframe(summary_df, use_container_width=True)
            
            # # Visualization section
            # st.subheader("📈 Performance Comparison")
            
            # col1, col2 = st.columns(2)
            
            # with col1:
            #     # Profit vs Risk scatter
            #     profit_risk_fig = create_profit_risk_scatter(
            #         successful_results,
            #         st.session_state.profit_matrix,
            #         st.session_state.risk_matrix
            #     )
            #     st.plotly_chart(profit_risk_fig, use_container_width=True)
            
            # with col2:
            #     # Algorithm comparison bars
            #     comparison_fig = create_comparison_bar_chart(
            #         successful_results,
            #         st.session_state.profit_matrix,
            #         st.session_state.risk_matrix
            #     )
            #     st.plotly_chart(comparison_fig, use_container_width=True)
            
            # # Detailed analysis for selected algorithm
            # st.subheader("🎯 Detailed Solution Analysis")
            
            # selected_algo = st.selectbox(
            #     "Select algorithm for detailed analysis:",
            #     list(successful_results.keys())
            # )
            
            # if selected_algo:
            #     result = successful_results[selected_algo]
            #     assignment = result['assignment']
                
            #     col1, col2 = st.columns(2)
                
            #     with col1:
            #         # Field assignment map
            #         st.subheader("Field Assignment Map")
            #         assignment_map = create_field_map(
            #             st.session_state.fields_data,
            #             assignment,
            #             st.session_state.crop_database
            #         )
            #         st.plotly_chart(assignment_map, use_container_width=True)
                
            #     with col2:
            #         # Crop allocation pie chart
            #         st.subheader("Crop Allocation Distribution")
                    
            #         crop_names = st.session_state.crop_database['crop_name'].tolist()
            #         crop_counts = np.bincount(assignment, minlength=len(crop_names))
                    
            #         # Filter out crops with zero allocation
            #         non_zero_indices = crop_counts > 0
            #         filtered_names = [crop_names[i] for i in range(len(crop_names)) if non_zero_indices[i]]
            #         filtered_counts = crop_counts[non_zero_indices]
                    
            #         pie_fig = go.Figure(data=[go.Pie(
            #             labels=filtered_names,
            #             values=filtered_counts,
            #             hole=0.3,
            #             textinfo='label+percent'
            #         )])
                    
            #         pie_fig.update_layout(title="Crop Distribution", height=400)
            #         st.plotly_chart(pie_fig, use_container_width=True)
                
            #     # Field-by-field breakdown
            #     st.subheader("Field-by-Field Assignment")
                
            #     assignment_details = []
            #     crop_names = st.session_state.crop_database['crop_name'].tolist()
                
            #     for i, (_, field) in enumerate(st.session_state.fields_data.iterrows()):
            #         crop_idx = assignment[i]
            #         crop_name = crop_names[crop_idx]
            #         profit = st.session_state.profit_matrix[i, crop_idx]
            #         risk = st.session_state.risk_matrix[i, crop_idx]
                    
            #         assignment_details.append({
            #             'Field ID': field['field_id'],
            #             'Area (ha)': field['area'],
            #             # 'Soil Type': field['soil_type'],
            #             'Assigned Crop': crop_name,
            #             'Expected Profit ($)': f"{profit:,.0f}",
            #             'Risk Score': f"{risk:.3f}",
            #             'Profit per ha': f"{profit/field['area']:,.0f}",
            #             'Irrigation': '✅' if field['irrigation_available'] else '❌'
            #         })
                
            #     assignment_df = pd.DataFrame(assignment_details)
            #     st.dataframe(assignment_df, use_container_width=True)
                
            #     # Constraint satisfaction check
            #     st.subheader("Constraint Satisfaction Analysis")
                
            #     constraint_checks = []
                
            #     # Budget constraint
            #     total_cost = sum(
            #         st.session_state.crop_database.iloc[assignment[i]]['cost_per_ha'] * 
            #         st.session_state.fields_data.iloc[i]['area']
            #         for i in range(len(assignment))
            #     )
            #     budget_satisfied = total_cost <= st.session_state.constraints['total_budget']
                
            #     constraint_checks.append({
            #         'Constraint': 'Total Budget',
            #         'Required': f"≤ ${st.session_state.constraints['total_budget']:,.0f}",
            #         'Actual': f"${total_cost:,.0f}",
            #         'Status': '✅ Satisfied' if budget_satisfied else '❌ Violated'
            #     })
                
            #     # Irrigation constraint
            #     total_water = sum(
            #         st.session_state.crop_database.iloc[assignment[i]]['water_requirement'] * 
            #         st.session_state.fields_data.iloc[i]['area']
            #         for i in range(len(assignment))
            #     )
            #     irrigation_satisfied = total_water <= st.session_state.constraints['irrigation_capacity']
                
            #     constraint_checks.append({
            #         'Constraint': 'Irrigation Capacity',
            #         'Required': f"≤ {st.session_state.constraints['irrigation_capacity']:,.0f} mm·ha",
            #         'Actual': f"{total_water:,.0f} mm·ha",
            #         'Status': '✅ Satisfied' if irrigation_satisfied else '❌ Violated'
            #     })
                
            #     # Diversification constraint
            #     crop_counts = np.bincount(assignment, minlength=len(crop_names))
            #     max_crop_ratio = max(crop_counts) / len(assignment)
            #     diversification_satisfied = max_crop_ratio <= st.session_state.constraints['max_same_crop_ratio']
                
            #     constraint_checks.append({
            #         'Constraint': 'Max Same Crop Ratio',
            #         'Required': f"≤ {st.session_state.constraints['max_same_crop_ratio']*100:.0f}%",
            #         'Actual': f"{max_crop_ratio*100:.0f}%",
            #         'Status': '✅ Satisfied' if diversification_satisfied else '❌ Violated'
            #     })
                
            #     constraint_df = pd.DataFrame(constraint_checks)
            #     st.dataframe(constraint_df, use_container_width=True)
                
            #     # Export results
            #     st.subheader("Export Results")
                
            #     col1, col2 = st.columns(2)
                
            #     with col1:
            #         if st.button("Export Assignment CSV"):
            #             csv_data = assignment_df.to_csv(index=False)
            #             st.download_button(
            #                 label="Download Assignment",
            #                 data=csv_data,
            #                 file_name=f"{selected_algo}_assignment.csv",
            #                 mime="text/csv"
            #             )
                
            #     with col2:
            #         if st.button("Export Full Results"):
            #             # Prepare comprehensive results
            #             full_results = {
            #                 'algorithm': selected_algo,
            #                 'assignment': assignment,
            #                 'total_profit': sum(st.session_state.profit_matrix[j, assignment[j]] for j in range(len(assignment))),
            #                 'total_risk': sum(st.session_state.risk_matrix[j, assignment[j]] for j in range(len(assignment))),
            #                 'constraint_satisfaction': constraint_checks,
            #                 'field_details': assignment_details
            #             }
                        
            #             st.download_button(
            #                 label="Download Full Results",
            #                 data=str(full_results),
            #                 file_name=f"{selected_algo}_full_results.json",
            #                 mime="application/json"
            #             )

# QAOA-specific analysis
if st.session_state.optimization_results and 'QAOA' in st.session_state.optimization_results:
    st.header("🔬 QAOA-Specific Analysis")
    
    qaoa_result = st.session_state.optimization_results['QAOA']
    
    if 'assignment' in qaoa_result:
        col1, col2 = st.columns(2)
        
        with col1:
            # QAOA convergence plot
            st.subheader("QAOA Convergence")
            convergence_fig = create_convergence_plot(qaoa_result)
            st.plotly_chart(convergence_fig, use_container_width=True)
        
        with col2:
            # QAOA parameters
            st.subheader("Optimized QAOA Parameters")
            
            if 'parameters' in qaoa_result:
                params = qaoa_result['parameters']
                p_layers = len(params) // 2
                
                param_data = []
                for i in range(p_layers):
                    param_data.append({
                        'Layer': i + 1,
                        'Beta (Mixer)': f"{params[i]:.4f}",
                        'Gamma (Cost)': f"{params[i + p_layers]:.4f}"
                    })
                
                param_df = pd.DataFrame(param_data)
                st.dataframe(param_df, use_container_width=True)
            
            # Quantum metrics
            st.subheader("Quantum Metrics")
            
            if 'probability' in qaoa_result:
                st.metric("Solution Probability", f"{qaoa_result['probability']:.4f}")
            
            if 'cost' in qaoa_result:
                st.metric("Final Cost Function", f"{qaoa_result['cost']:.2f}")
            
            if 'optimization_success' in qaoa_result:
                status = "✅ Converged" if qaoa_result['optimization_success'] else "⚠ Did not converge"
                st.metric("Optimization Status", status)

# Navigation hint
if st.session_state.optimization_results:
    st.success("✅ Optimization complete! Proceed to *Results Analysis* for detailed comparisons and visualizations.")
else:
    st.info("💡 Configure optimization parameters and run algorithms to see results.")