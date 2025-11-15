# VLSI Fault Simulator with Fault Collapsing

This is a Python-based tool, developed for the "VLSI Testing & Reliability" course at UIC (University of Illinois at Chicago), to simulate and analyze stuck-at faults in digital circuits.

The tool parses **ISCAS-85 (.bench) circuit files** and provides a framework for fault simulation and reduction.

## Key Features

* **Circuit Parser:** Reads `.bench` files, decodes gates (AND, OR, NAND, XOR, etc.), and builds a levelized internal representation of the circuit graph.
* **Fault Simulation Engine:**
    * Performs "good" (fault-free) simulation to get a baseline correct output for a given input vector.
    * Injects specific **stuck-at faults** (output faults, branch faults) and runs "faulty" simulation to determine if the fault is detected (i.e., if the output differs from the "good" run).
* **Fault Collapsing (Reduction):**
    * Implements core logic-level fault reduction algorithms to minimize the initial fault list, making testing more efficient.
    * **Fault Equivalence:** Collapses faults based on gate logic (e.g., an input stuck-at-0 on an AND gate is equivalent to the output stuck-at-0).
    * **Fault Dominance:** Further reduces the list by applying dominance rules.

## How to Run


```bash
python fault_simulator.py
```