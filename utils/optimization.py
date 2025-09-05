import numpy as np
import pandas as pd
from scipy.optimize import minimize, linprog
from itertools import product
import random

def initialize_optimization_state():
    """Initialize optimization-related session state"""
    return {
        'qaoa_params': {'p_layers': 3, 'max_iter': 100},
        'comparison_methods': ['QAOA', 'Greedy', 'Linear_Programming'],
        'optimization_complete': False
    }


import numpy as np
from qiskit_algorithms import QAOA
from qiskit_algorithms.optimizers import COBYLA, SPSA
from qiskit_optimization import QuadraticProgram
from qiskit_optimization.algorithms import MinimumEigenOptimizer
from qiskit_aer import Aer
from qiskit.utils import QuantumInstance
from qiskit.primitives import Sampler
from pulp import LpProblem, LpVariable, LpMaximize, lpSum

# -----------------------------
# QAOA Optimizer
# -----------------------------
class QAOAOptimizer:
    """QAOA optimizer using Qiskit (compatible with current Qiskit versions)"""

    def __init__(self, p_layers=3, max_iter=100, optimizer_name='COBYLA'):
        self.p_layers = p_layers
        self.max_iter = max_iter
        self.optimizer_name = optimizer_name

    def create_quadratic_program(self, profit_matrix):
        n_fields, n_crops = profit_matrix.shape
        qp = QuadraticProgram()

        # Binary decision variables
        for i in range(n_fields):
            for j in range(n_crops):
                qp.binary_var(name=f'x_{i}_{j}')

        # Objective: maximize total profit
        linear = {f'x_{i}_{j}': -profit_matrix[i, j] for i in range(n_fields) for j in range(n_crops)}
        qp.maximize(linear=linear)

        # Constraint: each field gets exactly one crop
        for i in range(n_fields):
            vars_in_field = [f'x_{i}_{j}' for j in range(n_crops)]
            qp.linear_constraint(
                linear={v: 1 for v in vars_in_field},
                sense='==',
                rhs=1,
                name=f'field_{i}_one_crop'
            )

        return qp

    def optimize(self, profit_matrix,constraints=None, penalty_weights=None):
        qp = self.create_quadratic_program(profit_matrix)

        # Optimizer selection
        if self.optimizer_name.upper() == 'COBYLA':
            optimizer = COBYLA(maxiter=self.max_iter)
        elif self.optimizer_name.upper() == 'SPSA':
            optimizer = SPSA(maxiter=self.max_iter)
        else:
            optimizer = COBYLA(maxiter=self.max_iter)

        # Backend for simulation
        backend = Aer.get_backend('aer_simulator_statevector')
       
        sampler = Sampler()
        # QAOA instance (with QuantumInstance)
        qaoa = QAOA(optimizer=optimizer, reps=self.p_layers,sampler=sampler)
        meo = MinimumEigenOptimizer(qaoa)

        # Solve
        result = meo.solve(qp)

        # Extract assignment
        n_fields, n_crops = profit_matrix.shape
        assignment = []
        for i in range(n_fields):
            for j in range(n_crops):
                if result.variables_dict[f'x_{i}_{j}'] >= 0.5:
                    assignment.append(j)
                    break

        return {
            'assignment': assignment,
            'objective_value': result.fval,
            'status': result.status,
            'method': 'Qiskit_QAOA'
        }







class MockQAOAOptimizer:
    """Mock QAOA optimizer that simulates quantum optimization behavior"""
    
    def __init__(self, p_layers=3, max_iter=100):
        self.p_layers = p_layers
        self.max_iter = max_iter
        self.cost_history = []
        
    def create_qubo_matrix(self, profits, constraints, penalty_weights):
        """Create QUBO matrix from profit matrix and constraints"""
        n_fields, n_crops = profits.shape
        n_vars = n_fields * n_crops
        
        # Initialize QUBO matrix
        Q = np.zeros((n_vars, n_vars))
        
        # Add profit terms (diagonal elements)
        for i in range(n_fields):
            for j in range(n_crops):
                var_idx = i * n_crops + j
                Q[var_idx, var_idx] = -profits[i, j]  # Negative for maximization
        
        # Add constraint penalties
        # One crop per field constraint
        for i in range(n_fields):
            for j1 in range(n_crops):
                for j2 in range(j1 + 1, n_crops):
                    var1 = i * n_crops + j1
                    var2 = i * n_crops + j2
                    Q[var1, var2] += penalty_weights['one_crop_per_field']
                    Q[var2, var1] += penalty_weights['one_crop_per_field']
        
        return Q
    
    def simulate_qaoa_evolution(self, Q, beta_params, gamma_params):
        """Simulate QAOA quantum evolution"""
        n_vars = Q.shape[0]
        
        # Initialize with equal superposition
        state_amplitudes = np.ones(2**n_vars) / np.sqrt(2**n_vars)
        
        # Simulate p layers of QAOA
        for p in range(self.p_layers):
            # Cost unitary (diagonal in computational basis)
            for i in range(2**n_vars):
                bitstring = [(i >> j) & 1 for j in range(n_vars)]
                cost = self.evaluate_cost(bitstring, Q)
                phase = gamma_params[p] * cost
                state_amplitudes[i] *= np.exp(-1j * phase)
            
            # Mixer unitary (X rotations - simplified)
            for var in range(n_vars):
                angle = 2 * beta_params[p]
                # Simplified mixer simulation
                state_amplitudes = self.apply_x_rotation(state_amplitudes, var, angle)
        
        # Measure probabilities
        probabilities = np.abs(state_amplitudes)**2
        return probabilities
    
    def apply_x_rotation(self, amplitudes, qubit, angle):
        """Apply X rotation to specific qubit (simplified)"""
        # This is a simplified simulation of X rotation
        n_vars = int(np.log2(len(amplitudes)))
        new_amplitudes = amplitudes.copy()
        
        for i in range(len(amplitudes)):
            # Flip the qubit and add contribution
            flipped = i ^ (1 << qubit)
            rotation_matrix = np.array([[np.cos(angle/2), -1j*np.sin(angle/2)],
                                      [-1j*np.sin(angle/2), np.cos(angle/2)]])
            
            qubit_state = (i >> qubit) & 1
            if qubit_state == 0:
                new_amplitudes[i] = rotation_matrix[0,0] * amplitudes[i] + rotation_matrix[0,1] * amplitudes[flipped]
            else:
                new_amplitudes[i] = rotation_matrix[1,0] * amplitudes[flipped] + rotation_matrix[1,1] * amplitudes[i]
        
        return new_amplitudes
    
    def evaluate_cost(self, bitstring, Q):
        """Evaluate QUBO cost for a given bitstring"""
        x = np.array(bitstring)
        return x.T @ Q @ x
    
    def classical_optimization(self, Q):
        """Classical optimization of QAOA parameters"""
        n_vars = Q.shape[0]
        
        def objective(params):
            beta_params = params[:self.p_layers]
            gamma_params = params[self.p_layers:]
            
            # Simulate QAOA
            probabilities = self.simulate_qaoa_evolution(Q, beta_params, gamma_params)
            
            # Calculate expected cost
            expected_cost = 0
            for i, prob in enumerate(probabilities):
                bitstring = [(i >> j) & 1 for j in range(n_vars)]
                cost = self.evaluate_cost(bitstring, Q)
                expected_cost += prob * cost
            
            return expected_cost
        
        # Random initialization of parameters
        initial_params = np.random.uniform(0, 2*np.pi, 2*self.p_layers)
        
        # Optimize
        result = minimize(objective, initial_params, method='COBYLA', 
                         options={'maxiter': self.max_iter})
        
        return result
    
    def extract_best_solution(self, Q, optimal_params):
        """Extract best solution from optimized QAOA"""
        n_vars = Q.shape[0]
        beta_params = optimal_params[:self.p_layers]
        gamma_params = optimal_params[self.p_layers:]
        
        # Get final probabilities
        probabilities = self.simulate_qaoa_evolution(Q, beta_params, gamma_params)
        
        # Sample from distribution (or take most probable)
        best_idx = np.argmax(probabilities)
        best_bitstring = [(best_idx >> j) & 1 for j in range(n_vars)]
        
        return best_bitstring, probabilities[best_idx]
    
    def optimize(self, profit_matrix, constraints, penalty_weights):
        """Main optimization routine"""
        # Create QUBO matrix
        Q = self.create_qubo_matrix(profit_matrix, constraints, penalty_weights)
        
        # Optimize QAOA parameters
        optimization_result = self.classical_optimization(Q)
        
        # Extract best solution
        best_solution, probability = self.extract_best_solution(Q, optimization_result.x)
        
        # Convert bitstring to field-crop assignment
        n_fields, n_crops = profit_matrix.shape
        assignment = self.bitstring_to_assignment(best_solution, n_fields, n_crops)
        
        return {
            'assignment': assignment,
            'probability': probability,
            'cost': optimization_result.fun,
            'optimization_success': optimization_result.success,
            'parameters': optimization_result.x
        }
    
    
    def bitstring_to_assignment(self, bitstring, n_fields, n_crops):
      """Convert QAOA bitstring to field-crop assignment"""
      print("DEBUG bitstring type:", type(bitstring), "value:", bitstring)
      n_vars = n_fields * n_crops

    # Case 1: If bitstring is an int, convert to binary vector of length n_vars
      if isinstance(bitstring, (int, np.integer)):
          bitstring = [(bitstring >> j) & 1 for j in range(n_vars)]

    # Case 2: If bitstring is a string
      elif isinstance(bitstring, str):
          bitstring = [int(b) for b in bitstring.strip()]

    # Case 3: If bitstring is numpy array, convert to list
      elif hasattr(bitstring, 'tolist'):
          bitstring = bitstring.tolist()
      else:
          bitstring = list(bitstring)

    # Case 4: Now we know it's list-like, pad/truncate
      if len(bitstring) < n_vars:
          bitstring = list(bitstring) + [0] * (n_vars - len(bitstring))
      elif len(bitstring) > n_vars:
          bitstring = list(bitstring)[:n_vars]

      assignment = []
      print("DEBUG n_fields:", n_fields, "n_crops:", n_crops)

      for field in range(n_fields):
        field_crops = bitstring[field * n_crops:(field + 1) * n_crops]
        print("DEBUG field_crops type:", type(field_crops), "value:", field_crops)

        # Safety: if somehow int sneaks through
        if isinstance(field_crops, int):
            field_crops = [field_crops]

        # Valid: exactly one crop assigned
        assigned_crops = [i for i, assigned in enumerate(field_crops) if assigned == 1]
        if len(assigned_crops) == 1:
            assignment.append(assigned_crops[0])
        else:
            # Fallback: assign crop with highest "weight"
            assignment.append(int(np.argmax(field_crops)) if len(field_crops) > 0 else 0)

      print("DEBUG assignment (returning):", assignment)
      return assignment


class GreedyOptimizer:
    """Greedy heuristic optimizer"""
    
    def optimize(self, profit_matrix, constraints, penalty_weights):
        """Greedy optimization: assign highest profit crop to each field"""
        n_fields, n_crops = profit_matrix.shape
        assignment = []
        
        # Sort fields by total area (prioritize larger fields)
        field_order = list(range(n_fields))
        
        for field in field_order:
            # Find crop with highest adjusted profit for this field
            field_profits = profit_matrix[field, :]
            best_crop = np.argmax(field_profits)
            assignment.append(best_crop)
        
        total_profit = sum(profit_matrix[i, assignment[i]] for i in range(n_fields))
        
        return {
            'assignment': assignment,
            'total_profit': total_profit,
            'method': 'Greedy'
        }


def run_optimization_comparison(profit_matrix, constraints, penalty_weights):
    """Run all optimization methods and compare results"""
    results = {}
    
    # QAOA
    qaoa = MockQAOAOptimizer(p_layers=3, max_iter=50)
    results['QAOA'] = qaoa.optimize(profit_matrix, constraints, penalty_weights)
    
    # Greedy
    greedy = GreedyOptimizer()
    results['Greedy'] = greedy.optimize(profit_matrix, constraints, penalty_weights)
    
   
    return results

def calculate_solution_metrics(assignment, profit_matrix, risk_matrix, constraints):
    """Calculate comprehensive metrics for a solution"""
    n_fields = len(assignment)
    
    # Total profit
    total_profit = sum(profit_matrix[i, assignment[i]] for i in range(n_fields))
    
    # Total risk
    total_risk = sum(risk_matrix[i, assignment[i]] for i in range(n_fields))
    
    # Diversification index (Shannon entropy)
    crop_counts = np.bincount(assignment, minlength=profit_matrix.shape[1])
    crop_probabilities = crop_counts / n_fields
    diversification = -sum(p * np.log(p + 1e-10) for p in crop_probabilities if p > 0)
    
    # Constraint violations
    violations = {
        'rotation_violations': 0,  # Simplified
        'water_violations': 0,     # Would need field water data
        'budget_violations': 0     # Would need cost calculation
    }
    
    return {
        'total_profit': total_profit,
        'total_risk': total_risk,
        'profit_per_field': total_profit / n_fields,
        'risk_per_field': total_risk / n_fields,
        'diversification_index': diversification,
        'constraint_violations': violations,
        'sharpe_ratio': total_profit / (total_risk + 1e-10)
    }