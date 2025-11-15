from pprint import pprint
import random
from tabulate import tabulate
import copy


# Define the equivalence rules for each gate type 
gates_equivalence_library = {
    # Gates with one controlling value
    'AND':  {0: 0},
    'NAND': {0: 1},
    'OR':   {1: 1},
    'NOR':  {1: 0},

    # Gates with multiple equivalences
    'NOT':  {0: 1, 1: 0},
    'BUF':  {0: 0, 1: 1},

    # Gates with no controlling value
    'XOR':  {},
    'XNOR': {},
}


# Define the dominance rules for each gate type 
gates_dominance_library = {
    'AND':  (1, 1), 
    'NAND': (1, 0),  
    'OR':   (0, 0),  
    'NOR':  (0, 1),  
}


# Define the gate results given input values (for simulation purposes)
gate_logic = {
    'AND':  lambda inputs: int(all(inputs)),
    'NAND': lambda inputs: int(not all(inputs)),
    'OR':   lambda inputs: int(any(inputs)),
    'NOR':  lambda inputs: int(not any(inputs)),
    'XOR':  lambda inputs: int(sum(inputs) % 2),
    'XNOR': lambda inputs: int((sum(inputs) % 2) == 0),
    'NOT':  lambda inputs: int(not inputs[0]),
    'BUF':  lambda inputs: int(inputs[0]),
}


# Decode each line of the circuit "file"
def decode_line(content, line):

    # Ignore comments and empty lines
    if line.startswith("#") or line == "":
        return content

    # Input line
    if line.startswith('INPUT'):
        gate_name = line.replace("INPUT(", "").replace(")", "")

        gate_dict = {
                'outputs': [gate_name],
                'type': 'INPUT',
                'inputs': None,
                'level': 0,
                'value': None,
                'is_output': None
            }
        
        content[gate_name] = gate_dict

    # Output line
    elif line.startswith('OUTPUT'):
        gate_name = line.replace("OUTPUT(", "").replace(")", "")

        if gate_name in content:
            
            # Set the gate to be an OUTPUT gate
            gate_type = content[gate_name]['type']
            gate_inputs = content[gate_name]['inputs']
            
            content[gate_name].update({
                'outputs': [gate_name],
                'type': gate_type,
                'inputs': gate_inputs,
                'level': None,
                'value': None,
                'is_output': True
            })
        else:

            # Create a new node for an OUTPUT gate
            gate_dict = {
                'type': 'OUTPUT'
            }
    
            content[gate_name] = gate_dict

    # Gate line
    else:

        # Separate the gate output from the gate type and inputs
        parts = line.split("=")
        gate_output = parts[0].strip()
        gate_info = parts[1].strip().replace("(", ",").replace(")", "").split(",")
        gate_type = gate_info[0]
        gate_inputs = [x.strip() for x in gate_info[1:]]

        # if the gate output is already in content and is an OUTPUT, update it
        if gate_output in content and content[gate_output]['type'] == 'OUTPUT':

            # Update the node that was just a placeholder 'OUTPUT'
            content[gate_output].update({
                'outputs': [gate_output],
                'type': gate_type,
                'inputs': gate_inputs,
                'level': None,
                'value': None,
                'is_output': True
            })
        else:

            # Create a new node for an internal gate
            gate_dict = {
                'outputs': [gate_output],
                'type': gate_type,
                'inputs': gate_inputs,
                'level': None,
                'value': None,
                'is_output': False
            }
            content[gate_output] = gate_dict


# Function to read the circuit lines from a file (input_circuit.txt)
def read_circuit_lines(file_path):
    try:
        with open(file_path, 'r') as file:

            # Initialize content dictionary
            content = {}

            # Read and decode each line
            for line in file:
                decode_line(content, line.strip())

            return content

    except FileNotFoundError:
        print(f"Error: Could not find the file '{file_path}'")
        return None


# Print the data read from the circuit "file" in a formatted way
def formatted_print(content):
    print("=====================")
    print("   Circuit Summary   ")
    print("=====================")
    print()


    # Inputs
    input_table = []
    for i, (name, data) in enumerate(content.items()):
        if data['type'] == 'INPUT':
            input_table.append([i + 1, name])

    print("Inputs")
    print(tabulate(input_table, headers=["#", "Name"], tablefmt="grid"))
    print()

    # Outputs
    output_table = []
    for i, (name, data) in enumerate(content.items()):
        if data['type'] != 'INPUT' and data['is_output']:
            output_table.append([i + 1, name])

    print("Outputs")
    print(tabulate(output_table, headers=["#", "Name"], tablefmt="grid"))
    print()

    # Gates
    gate_table = []
    for name, data in content.items():
        if data['type'] != 'INPUT':
            input_gates_list = ", ".join(data['inputs'])
            gate_type = data['type']
            if gate_type != "NOT":
                gate_type = f"{gate_type} ({len(data['inputs'])})"
            
            gate_table.append([name, gate_type, input_gates_list, data['level']])


    print("Gates")
    print(
        tabulate(gate_table,
                 headers=["Output Node", "Gate Type", "Inputs", "Level"],
                 tablefmt="grid"))


# Function to find the levels of all gates in the circuit
def find_gates_levels(content):
    
    # Variable to track if any levels were updated in an iteration
    changed = True


    while (changed):
        changed = False
        
        for gate_data in content.values():

            # Skip if level is already set
            if gate_data.get('level') is not None:
                continue

            inputs_done = True
            max_input_level = 0

            # Check levels of all inputs
            for gate_input in gate_data['inputs']:
                input_level = content[gate_input]['level']

                # If any input level is None, we can't set this gate's level yet
                if input_level is None:
                    inputs_done = False
                    break

                # Track the maximum input level
                if input_level > max_input_level:
                    max_input_level = input_level

            # If all input levels are known, set this gate's level
            if inputs_done:
                gate_data['level'] = max_input_level + 1 
                changed = True
            
    return content


# Function to generate the full fault list for the circuit
def generate_full_fault_list(content):
    fault_list = set()

    # Add stuck-at faults for inputs
    for name, gate in content.items():

        fault_list.add(f"{name}-0")
        fault_list.add(f"{name}-1")

        # Stuck-at for gates
        if gate['type'] != 'INPUT':

            for input in gate['inputs']:
                fault_list.add(f"{name}-{input}-0")
                fault_list.add(f"{name}-{input}-1")

            # If the gate is an output, add output stuck-at faults
            if gate['is_output']:
                fault_list.add(f"{name}-OUT-0")
                fault_list.add(f"{name}-OUT-1")

    return fault_list


# Function to calculate the fanout of each node in the circuit
def calculate_fanout(content):

    # Initialize the fanout map
    fanout_map = {node_name: [] for node_name in content}

    # Populate the fanout map
    for gate_name, data in content.items():
        if data['type'] != 'INPUT':
            for input_node in data['inputs']:
                if input_node in fanout_map:
                    fanout_map[input_node].append(gate_name)

    # Add self-loop for output nodes
    for node_name, data in content.items():
        if data['is_output']:

            # If a node is an output, it means its signal is leaving.
            if node_name not in fanout_map[node_name]:
                fanout_map[node_name].append(node_name)

    return fanout_map


# Helper function to find the representative (end point) of a fault in the equivalence map
def find_representative(fault, fault_map):

    # Find the end of the chain and record the path to get there
    path_to_root = []
    current_fault = fault
    while current_fault != fault_map[current_fault]:
        path_to_root.append(current_fault)
        current_fault = fault_map[current_fault]
    
    root = current_fault

    # Make all nodes in the path point directly to the root
    for f in path_to_root:
        fault_map[f] = root
        
    return root


# Function to flatten the fault map by ensuring all faults point directly to their final representative
def flatten_fault_map(fault_map, find_representative):

    # Iterate over a copy of the keys because the map might be modified
    for fault in list(fault_map.keys()):

        # For each fault, find its ultimate representative and update the map
        fault_map[fault] = find_representative(fault, fault_map)
    return fault_map


# Function to collapse faults through fanout of one
def collapse_fanout_one_faults(fault_map, fanout_map):
    
    # Iterate through each wire in the fanout map
    for start_name, destination_gates in fanout_map.items():
        
        # Check if the fanout for this wire is exactly 1
        if len(destination_gates) == 1:
            
            # Get the single destination gate
            destination_gate = destination_gates[0]
            
            # Determine the name of the end fault based on the case: Internal Branch or Primary Output

            if start_name == destination_gate:
                
                # Primary Output case
                end_fault_0 = f"{start_name}-OUT-0"
                end_fault_1 = f"{start_name}-OUT-1"
            else:

                # Internal Branch case
                end_fault_0 = f"{destination_gate}-{start_name}-0"
                end_fault_1 = f"{destination_gate}-{start_name}-1"

            # Define the names for the beginning faults
            start_fault_0 = f"{start_name}-0"
            start_fault_1 = f"{start_name}-1"


            # --- Handle Stuck-at-0 Fault ---
            # Check if both faults actually exist in the map before proceeding
            if start_fault_0 in fault_map and end_fault_0 in fault_map:

                # Find the representatives of both faults and collapse them
                rep_start_0 = find_representative(start_fault_0, fault_map)
                rep_end_0 = find_representative(end_fault_0, fault_map)

                # Make the representative of the end fault point to the start fault
                if rep_end_0 != rep_start_0:
                    # print(f"Collapsing fanout of one: '{rep_end_0}' -> '{rep_start_0}'")
                    fault_map[rep_end_0] = rep_start_0

            # --- Handle Stuck-at-1 Fault ---
            # Check if both faults actually exist in the map before proceeding
            if start_fault_1 in fault_map and end_fault_1 in fault_map:

                # Find the representatives of both faults and collapse them
                rep_start_1 = find_representative(start_fault_1, fault_map)
                rep_end_1 = find_representative(end_fault_1, fault_map)

                # Make the representative of the end fault point to the start fault
                if rep_end_1 != rep_start_1:
                    # print(f"Collapsing fanout of one: '{rep_end_1}' -> '{rep_start_1}'")
                    fault_map[rep_end_1] = rep_start_1

    return fault_map


# Function to remove faults by equivalence
def remove_by_equivalence(fault_list, fanout_map, content):

    fault_map = {fault: fault for fault in fault_list}

    # First, collapse faults through fanout of one
    fault_map = collapse_fanout_one_faults(fault_map, fanout_map)

    # Iterate through each node in the circuit
    for node_name, data in content.items():
        
        # We only care about gates
        if data['type'] != 'INPUT':
            
            # Get the equivalence rules for the current gate type
            equivalence_rules = gates_equivalence_library[data['type']]
            
            # For each rule for this gate type, map input faults to output faults
            for input_fault, output_fault in equivalence_rules.items():
                
                # The output fault is the representative for this equivalence class
                output_fault_name = f"{node_name}-{output_fault}"
                rep_output = find_representative(output_fault_name, fault_map)
                
                # Find the corresponding input faults and map them
                for input_node in data['inputs']:
                    fault_name = f"{node_name}-{input_node}-{input_fault}"
                    
                    # Make sure this fault exists before trying to collapse it
                    if fault_name in fault_map:
                        rep = find_representative(fault_name, fault_map)

                        # Update the map: the input representative now points to the output representative
                        if rep != rep_output:
                            # print(f"Collapsing input '{rep}' -> gate output '{rep_output}'")
                            fault_map[rep] = rep_output
                            
    return fault_map


# Function to remove faults by dominance
def remove_by_dominance(fault_map, content):

    # Create a snapshot of the fault map before this phase, handle each gate independently
    map_snapshot = fault_map.copy()
    
    # Iterate through each node in the circuit
    for node_name, data in content.items():
        gate_type = data['type']

        if gate_type == 'INPUT':
            continue

        # Check if there is a rule for this gate type
        if gate_type in gates_dominance_library:
            input_val, output_val = gates_dominance_library[gate_type]

            # Identify the output fault to be removed
            dominated_fault = f"{node_name}-{output_val}"
            if dominated_fault not in map_snapshot:
                continue

            # Find its first input node 
            target_dominant_fault = None
            if data['inputs']:
                first_input_node = data['inputs'][0]
                first_dominant_fault_name = f"{node_name}-{first_input_node}-{input_val}"
                if first_dominant_fault_name in map_snapshot:
                    target_dominant_fault = first_dominant_fault_name

            # If we didn't find a valid target, stop
            if target_dominant_fault is None:
                continue

            # Find the representatives for the dominated and the target dominant fault
            rep_dominated = find_representative(dominated_fault, map_snapshot)
            rep_dominant_target = find_representative(target_dominant_fault, map_snapshot)

            # Perform the collapse if they are different
            if rep_dominated != rep_dominant_target:
                # print(f"Dominance Collapse: '{rep_dominated}' -> '{rep_dominant_target}'")
                fault_map[rep_dominated] = rep_dominant_target
    
    return fault_map


# Function to generate and reduce the fault list
def generate_fault_list(content):

    # Generate the full fault list
    full_fault_list = generate_full_fault_list(content)

    # Print the initial fault map in a formatted way
    sorted_faults = sorted(full_fault_list)
    num_columns = 5  
    col_width = 15   

    num_rows = (len(sorted_faults) + num_columns - 1) // num_columns

    print("Initial Full Fault List:")
    for r in range(num_rows):
        line_to_print = ""
        for c in range(num_columns):
            index = r + c * num_rows
            if index < len(sorted_faults):
                line_to_print += sorted_faults[index].ljust(col_width)
        print(line_to_print)

    # Calculate the fanout of each node
    fanout_map = calculate_fanout(content)
    
    # Remove the duplicates by equivalence
    fault_map = remove_by_equivalence(full_fault_list, fanout_map, content)

    # Flatten the fault map to ensure all faults point directly to their representatives
    fault_map = flatten_fault_map(fault_map, find_representative)

    # Remove the duplicates by dominance
    fault_map = remove_by_dominance(fault_map, content)

    # Flatten the fault map again after dominance
    fault_map = flatten_fault_map(fault_map, find_representative)

    return fault_map


# Function to simulate the circuit without any faults
def circuit_simulate(input_vector, original_content):

    # Create a copy of the original content to simulate on
    content = copy.deepcopy(original_content)

    # Set the input values - level 0
    changed_nodes_at_this_level = []

    for i, (name, data) in enumerate(content.items()):
        
        if data['type'] == 'INPUT':

            # Assign input values from the input vector starting from the LSB
            data['value'] = input_vector[len(input_vector) - 1 - i]
            changed_nodes_at_this_level.append(f"{name}={data['value']}")

    # For QUESTION 3, 4: Uncomment the line below to see the level 0 status
    # print(f"Level 0: {', '.join(changed_nodes_at_this_level)}")


    # Simulate the circuit level by level
    max_level = max(data['level'] for data in content.values() if data['level'] is not None)

    for level in range(1, max_level + 1):
        
        changed_nodes_at_this_level = []
        
        for name, data in content.items():
            if data['level'] == level:
                input_values = [content[input_name]['value'] for input_name in data['inputs']]
                data['value'] = gate_logic[data['type']](input_values)
                changed_nodes_at_this_level.append(f"{name}={data['value']}")


        # For QUESTION 3, 4: Uncomment the line below to see the level status
        # print(f"Level {level}: {', '.join(changed_nodes_at_this_level)}")



    # Collect the output values
    output_node_names = [name for name, data in content.items() if data['is_output']]
    output_node_names.sort()
    output_values = []
    for name in output_node_names:
        output_values.append(f"{name}={content[name]['value']}")

    return output_values


# Function to simulate the circuit for all faults in the reduced fault map
def all_faults_simulate(input_vector, content, fault_list):

    # Dictionary to store results for all faults
    all_fault_results = {}

    # Simulate the circuit for each unique fault in the reduced fault map
    # unique_faults = set(fault_list.values())

    # Simulate the circuit for each fault in the full fault list
    for fault in fault_list:
    # for fault in unique_faults:
        result = fault_simulate(input_vector, content, fault)
        all_fault_results[fault] = result
    
    return all_fault_results


# Function to simulate the circuit for all faults in the reduced fault map with detection
def all_faults_simulate_with_detection(input_vector, content, fault_list):

    # Dictionary to store results for all faults
    all_fault_results = {}

    # Simulate the circuit for each unique fault in the reduced fault map
    # unique_faults = set(fault_list.values())

    for fault in fault_list:
    # for fault in unique_faults:
        result = is_fault_detected(input_vector, content, fault)
        all_fault_results[fault] = result

    return all_fault_results


# Function to simulate the circuit with a specific fault injected
def fault_simulate(input_vector, original_content, fault ):

    # Optionally print the fault being simulated
    # print(f"Simulating with fault: {fault}")

    # Create a copy of the original content to simulate on
    content = copy.deepcopy(original_content)

    # Parse the fault string to determine its type and details
    parts = fault.split('-')
    fault_details = {}

    if len(parts) == 2: 
        # Gate output/primary input fault: 'G3-0'
        fault_details['type'] = 'gopi'
        fault_details['node'] = parts[0]
        fault_details['value'] = int(parts[1])
    elif len(parts) == 3 and parts[1] == 'OUT': 
        # Primary output fault: 'G3-OUT-0'
        fault_details['type'] = 'po'
        fault_details['node'] = parts[0]
        fault_details['value'] = int(parts[2])
    elif len(parts) == 3:
        # Gate input fault: 'G3-G1-0'
        fault_details['type'] = 'gi'
        fault_details['gate'] = parts[0]  
        fault_details['node'] = parts[1]  
        fault_details['value'] = int(parts[2])

    # Apply primary input simulation values
    changed_nodes_at_this_level = []

    input_nodes = [name for name, data in content.items() if data['type'] == 'INPUT']
    for i, node_name in enumerate(input_nodes):
        content[node_name]['value'] = input_vector[len(input_vector) - 1 - i]
        changed_nodes_at_this_level.append(f"{node_name}={content[node_name]['value']}")

    # QUESTION 5, 6: Uncomment the line below to see level 0 status       
    # print(f"Level 0: {', '.join(changed_nodes_at_this_level)}")

    
    # If the fault is a primary input fault, set it now
    if fault_details.get('type') == 'gopi' and content[fault_details['node']]['type'] == 'INPUT':
        content[fault_details['node']]['value'] = fault_details['value']

    # Simulate the circuit level by level
    max_level = max(data['level'] for data in content.values() if data['level'] is not None)
    for level in range(1, max_level + 1):
        changed_nodes_at_this_level = []

        for gate_name, data in content.items():
            if data['level'] == level:
                # Get input values, but check for a branch fault at this specific gate
                input_values = []
                for input_node in data['inputs']:
                    val = content[input_node]['value']
                    
                    # Check if there is a branch fault on this input of the gate
                    if (fault_details.get('type') == 'gi' and
                        fault_details.get('gate') == gate_name and
                        fault_details.get('node') == input_node):

                        # Use the fault value for this calculation only
                        val = fault_details['value']
                    input_values.append(val)
                
                # Calculate the gate's "good" output value
                data['value'] = gate_logic[data['type']](input_values)

                # Inject a gate output fault or primary output fault if it matches this gate
                if (fault_details.get('type') in ['gopi', 'po'] and
                    fault_details.get('node') == gate_name):
                    data['value'] = fault_details['value']

                changed_nodes_at_this_level.append(f"{gate_name}={data['value']}")

       
        # QUESTION 5, 6: Uncomment the line below to see some level statuses
        # print(f"Level {level}: {', '.join(changed_nodes_at_this_level)}")

    # Collect the output values
    output_node_names = [name for name, data in content.items() if data['is_output']]
    output_node_names.sort()
    output_values = []
    for name in output_node_names:
        output_values.append(f"{name}={content[name]['value']}")

    return output_values
        

# Function to reset all gate values to None
def reset_values(content):
    for data in content.values():
        data['value'] = None


# Function to create a robust sort key for circuit nodes
def robust_sort_key(item):

    # Extract the name and data from the item
    name = item[0]
    data = item[1]
    
    # 1. Create a tuple for level sorting, treating None as greater than any number
    level_tuple = (data['level'] is None, data['level'])


    try:
        # 2. Try to convert it to a number
        numeric_val = int(name)
        
        # If successful, return a tuple that puts numbers first
        # (level, 0 for "number", numeric value)
        return (level_tuple, 0, numeric_val)
    except ValueError:
        # 3. If it fails, it's a string (e.g. "a'")
        # Return a tuple that puts strings after numbers
        # (level, 1 for "string", string value)
        return (level_tuple, 1, name)
    

# Function to check if a fault is detected by comparing good and faulty outputs
def is_fault_detected(input_vector, content, fault):

    # Simulate the circuit without faults
    good_output = circuit_simulate(input_vector, content)

    # Simulate the circuit with the specified fault
    faulty_output = fault_simulate(input_vector, content, fault)

    # A fault is detected if the outputs differ
    return good_output != faulty_output


# Helper function to reverse a vector
def reverse_vector(vector):
    return vector[::-1]


# Function to adapt the input vector to match the number of inputs in the circuit
def adapt_input_vector(vector, data_content):

    num_inputs = sum(1 for data in data_content.values() if data['type'] == 'INPUT')

    # If the input vector is shorter than the number of inputs, pad with zeros
    if len(vector) < num_inputs:
        padding = [0] * (num_inputs - len(vector))
        return padding + vector
    # If the input vector is longer, truncate it
    elif len(vector) > num_inputs:
        return vector[-num_inputs:]
    else:
        return vector
    

# Main function
def main():

    #######################################################################
    # UNCOMMENT THE SECTION FOR THE QUESTION YOU WANT TO RUN              #
    # CMD + / to comment/uncomment a block of code in Replit              #
    # CMD + K, CMD + U/C to comment/uncomment a block of code in VSCode   #
    # For some questions, in some functinos, there are lines to uncomment #
    # In particular, for QUESTION 5, 6: Uncomment two print statements in #
    # the fault_simulate function to see level-by-level simulation status #
    # Similarly, for QUESTION 3, 4: Uncomment two print statements in the #
    # circuit_simulate function to see level-by-level simulation status   #
    #######################################################################
    

    ############# QUESTION 1 #############

    # # Read the circuit lines from the file
    # # iscas85 folder is at the same level as Project1.py
    # file_content = read_circuit_lines("iscas85/hw1.bench")

    # # Pre-process the circuit to find gate levels and other info
    # file_content = find_gates_levels(file_content)

    # # Order the dictionary by ascending levels and then by name 
    # sorted_items = sorted(file_content.items(), key=lambda x: (x[1]['level'] is None, x[1]['level'], x[0]))
    # ordered_content = dict(sorted_items)

    # # Print the formatted circuit summary
    # # formatted_print(ordered_content)

    # # Generate the full fault map and reduce it
    # fault_map = generate_fault_list(ordered_content)

    # # Print the final fault list in a formatted way
    # print("\nFinal Reduced Fault List:")
    # num_columns = 5  
    # col_width = 15   

    # num_rows = (len(set(fault_map.values())) + num_columns - 1) // num_columns

    # for r in range(num_rows):
    #     line_to_print = ""
    #     for c in range(num_columns):
    #         index = r + c * num_rows
    #         if index < len(set(fault_map.values())):
    #             line_to_print += list(fault_map.values())[index].ljust(col_width)
    #     print(line_to_print)

    # print()

    # print(f"Total Faults before reduction: {len(generate_full_fault_list(file_content))}")
    # print(f"Total Faults after reduction: {len(set(fault_map.values()))}")
    # print()




    ############# QUESTION 2 #############

    # # Read the circuit lines from the file
    # # iscas85 folder is at the same level as Project1.py
    # file_content = read_circuit_lines("iscas85/c432.bench")

    # # Pre-process the circuit to find gate levels and other info
    # file_content = find_gates_levels(file_content)

    # # Order the dictionary by ascending levels and then by name 
    # sorted_items = sorted(file_content.items(), key=lambda x: (x[1]['level'] is None, x[1]['level'], x[0]))
    # ordered_content = dict(sorted_items)

    # # Print the formatted circuit summary
    # # formatted_print(ordered_content)

    # # Generate the full fault map and reduce it
    # fault_map = generate_fault_list(ordered_content)

    # # Print the final fault list in a formatted way
    # print("\nFinal Reduced Fault List:")
    # num_columns = 5  
    # col_width = 15   

    # num_rows = (len(set(fault_map.values())) + num_columns - 1) // num_columns

    # for r in range(num_rows):
    #     line_to_print = ""
    #     for c in range(num_columns):
    #         index = r + c * num_rows
    #         if index < len(set(fault_map.values())):
    #             line_to_print += list(fault_map.values())[index].ljust(col_width)
    #     print(line_to_print)

    # print()

    # print(f"Total Faults before reduction: {len(generate_full_fault_list(file_content))}")
    # print(f"Total Faults after reduction: {len(set(fault_map.values()))}")
    # print()


    
    

    ############# QUESTION 3 #############

    # # Read the circuit lines from the file
    # # iscas85 folder is at the same level as Project1.py
    # file_content = read_circuit_lines("iscas85/hw1.bench")

    # # Pre-process the circuit to find gate levels and other info
    # file_content = find_gates_levels(file_content)

    # # Order the dictionary by ascending levels and then by name 
    # sorted_items = sorted(file_content.items(), key=lambda x: (x[1]['level'] is None, x[1]['level'], x[0]))
    # ordered_content = dict(sorted_items)

    # # Simulate the circuit with abc = 011
    # # Since inputs are assigned from LSB to MSB, and inputs are sorted alphabetically, we need to reverse the input vector
    # input_vector = [0, 1, 1]

    # # Adapt the input vector to match the number of inputs in the circuit
    # input_vector = adapt_input_vector(input_vector, ordered_content)

    # print()
    # print(f"Simulating input vector abc={input_vector}")
    # result = circuit_simulate(reverse_vector(input_vector), ordered_content)
    # print()
    # print(f"Simulation Result for input abc={input_vector}: {result}")
    # print()

    
    # # Simulate the circuit with abc = 101
    # input_vector = [1, 0, 1]

    # # Adapt the input vector to match the number of inputs in the circuit
    # input_vector = adapt_input_vector(input_vector, ordered_content)

    # print()
    # print(f"Simulating input vector abc={input_vector}")
    # result = circuit_simulate(reverse_vector(input_vector), ordered_content)
    # print()
    # print(f"Simulation Result for input abc={input_vector}: {result}")
    # print()


    
    

    ############# QUESTION 4 #############

    # # Read the circuit lines from the file
    # # iscas85 folder is at the same level as Project1.py
    # file_content = read_circuit_lines("iscas85/c6288.bench")

    # # Pre-process the circuit to find gate levels and other info
    # file_content = find_gates_levels(file_content)

    # # Order the dictionary by ascending levels and then by name 
    # sorted_items = sorted(file_content.items(), key=robust_sort_key)
    # ordered_content = dict(sorted_items)

    # # Simulate the circuit with input 0x0x00050007
    # # Since inputs are assigned from LSB to MSB, and inputs are sorted alphabetically, we need to reverse the input vector
    # input_vector = [0,0,0,0, 0,0,0,0, 0,0,0,0, 0,1,0,1, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,1,1,1]

    # # Adapt the input vector to match the number of inputs in the circuit
    # input_vector = adapt_input_vector(input_vector, ordered_content)

    # print()
    # print(f"Simulating input vector abc={input_vector}")
    # result = circuit_simulate(reverse_vector(input_vector), ordered_content)
    # print()
    # print(f"Simulation Result for input abc={input_vector}: {result}")
    # print()


    
    

    ############# QUESTION 5 #############

    # # Read the circuit lines from the file
    # # iscas85 folder is at the same level as Project1.py
    # file_content = read_circuit_lines("iscas85/hw1.bench")

    # # Pre-process the circuit to find gate levels and other info
    # file_content = find_gates_levels(file_content)

    # # Order the dictionary by ascending levels and then by name 
    # sorted_items = sorted(file_content.items(), key=robust_sort_key)
    # ordered_content = dict(sorted_items)

    # # Simulate the circuit with abc = 011, fault y-1 
    # # Since inputs are assigned from LSB to MSB, and inputs are sorted alphabetically, we need to reverse the input vector
    # input_vector = [0,1,1]

    # # Adapt the input vector to match the number of inputs in the circuit
    # input_vector = adapt_input_vector(input_vector, ordered_content)

    # print()
    # print(f"Simulating input vector abc={input_vector} with fault y-1")
    # result = fault_simulate(reverse_vector(input_vector), ordered_content, fault="y-1")
    # print()
    # print(f"Simulation Result for input abc={input_vector} with fault y-1: {result}")
    # print()



    # # Simulate the circuit with abc = 011, fault y-0
    # # Since inputs are assigned from LSB to MSB, and inputs are sorted alphabetically, we need to reverse the input vector
    # input_vector = [0,1,1]

    # # Adapt the input vector to match the number of inputs in the circuit
    # input_vector = adapt_input_vector(input_vector, ordered_content)

    # print()
    # print(f"Simulating input vector abc={input_vector} with fault y-0")
    # result = fault_simulate(reverse_vector(input_vector), ordered_content, fault="y-0")
    # print()
    # print(f"Simulation Result for input abc={input_vector} with fault y-0: {result}")
    # print()


    
    

    ############# QUESTION 6 #############

    # # Read the circuit lines from the file
    # # iscas85 folder is at the same level as Project1.py
    # file_content = read_circuit_lines("iscas85/c17.bench")

    # # Pre-process the circuit to find gate levels and other info
    # file_content = find_gates_levels(file_content)

    # # Order the dictionary by ascending levels and then by name 
    # sorted_items = sorted(file_content.items(), key=robust_sort_key)
    # ordered_content = dict(sorted_items)

    # # Simulate the circuit with input 12367 = 00000, fault 22-10-0
    # # Since inputs are assigned from LSB to MSB, and inputs are sorted alphabetically, we need to reverse the input vector
    # input_vector = [0,0,0,0,0]

    # # Adapt the input vector to match the number of inputs in the circuit
    # input_vector = adapt_input_vector(input_vector, ordered_content)
    
    # print()
    # print(f"Simulating input vector abc={input_vector} with fault 22-10-0")
    # result = fault_simulate(reverse_vector(input_vector), ordered_content, fault="22-10-0")
    # print()
    # print(f"Simulation Result for input abc={input_vector} with fault 22-10-0: {result}")
    # print()

    # # Simulate the circuit with input 12367 = 11111, fault 22-10-0
    # input_vector = [1,1,1,1,1]

    # # Adapt the input vector to match the number of inputs in the circuit
    # input_vector = adapt_input_vector(input_vector, ordered_content)

    # print()
    # print(f"Simulating input vector abc={input_vector} with fault 22-10-0")
    # result = fault_simulate(reverse_vector(input_vector), ordered_content, fault="22-10-0")
    # print()
    # print(f"Simulation Result for input abc={input_vector} with fault 22-10-0: {result}")
    # print()



    
    

    ############# QUESTION 7 #############

    # # Read the circuit lines from the file
    # # iscas85 folder is at the same level as Project1.py
    # file_content = read_circuit_lines("iscas85/hw1.bench")

    # # Pre-process the circuit to find gate levels and other info
    # file_content = find_gates_levels(file_content)

    # # Order the dictionary by ascending levels and then by name 
    # sorted_items = sorted(file_content.items(), key=robust_sort_key)
    # ordered_content = dict(sorted_items)

    # # Generate the full fault map
    # fault_map = generate_full_fault_list(ordered_content)

    # # Simulate the circuit with input abc = 011 for all the faults
    # # Since inputs are assigned from LSB to MSB, and inputs are sorted alphabetically, we need to reverse the input vector
    # input_vector = [0,1,1]

    # # Adapt the input vector to match the number of inputs in the circuit
    # input_vector = adapt_input_vector(input_vector, ordered_content)
    
    # print()
    # print(f"All Faults Simulation Results for input vector abc={input_vector}:")
    # all_faults_results = all_faults_simulate(reverse_vector(input_vector), ordered_content, fault_map)
    # print()
    # for fault, result in all_faults_results.items():   
    #     print(f"Given input: {input_vector} - Fault {fault}: Output = {result}")
    # print()



    # # Simulate the circuit with input abc = 101 for all the faults
    # input_vector = [1,0,1]

    # # Adapt the input vector to match the number of inputs in the circuit
    # input_vector = adapt_input_vector(input_vector, ordered_content)
    
    # print()
    # print(f"All Faults Simulation Results for input vector abc={input_vector}:")
    # all_faults_results = all_faults_simulate(reverse_vector(input_vector), ordered_content, fault_map)
    # print()
    # for fault, result in all_faults_results.items():   
    #     print(f"Given input: {input_vector} - Fault {fault}: Output = {result}")
    # print()

    
    

    # ############# QUESTION 8 #############

    # # Read the circuit lines from the file
    # # iscas85 folder is at the same level as Project1.py
    # file_content = read_circuit_lines("iscas85/c432.bench")

    # # Pre-process the circuit to find gate levels and other info
    # file_content = find_gates_levels(file_content)

    # # Order the dictionary by ascending levels and then by name 
    # sorted_items = sorted(file_content.items(), key=robust_sort_key)
    # ordered_content = dict(sorted_items)

    # # Generate the full fault list
    # fault_list = generate_full_fault_list(ordered_content)


    # # Simulate the circuit with input = 0xABCD1234, for all the faults
    # input_vector = [1,0,1,0, 1,0,1,1, 1,1,0,0, 1,1,0,1, 0,0,0,1, 0,0,1,0, 0,0,1,1, 0,1,0,0]

    # # Adapt the input vector to match the number of inputs in the circuit
    # input_vector = adapt_input_vector(input_vector, ordered_content)
    
    # print()
    # print(f"All Faults Simulation Results for input vector [0xABCD1234]:")
    # all_faults_results = all_faults_simulate(reverse_vector(input_vector), ordered_content, fault_list)
    # print()
    # for fault, result in all_faults_results.items():   
    #     print(f"Given input: [0xABCD1234] - Fault {fault}: Output = {result}")
    # print()
    # print()
    # print()


    # # Simulate the circuit with 10 random input vectors of 36 bits
    # for i in range(10):

    #     # Generate a random input vector of 36 bits
    #     input_vector = [random.randint(0, 1) for _ in range(36)]

    #     # Adapt the input vector to match the number of inputs in the circuit
    #     input_vector = adapt_input_vector(input_vector, ordered_content)

    #     print(f"All Faults Simulation Results with detection for random input vector {input_vector}:")
    #     all_faults_results = all_faults_simulate_with_detection(input_vector, ordered_content, fault_list)
        
    #     # Report how many faults were detected
    #     detected_count = sum(1 for detected in all_faults_results.values() if detected)
    #     print(f"Detected {detected_count} out of {len(all_faults_results)} faults.")
    #     print()

    return



# Run the main function
if __name__ == "__main__":

    main()
