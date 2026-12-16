import ast
import json
import re
import textwrap
from collections import deque
from pathlib import Path


PROJECT_DIRECTORY = Path(__file__).resolve().parent  # keep project paths independent of the working directory


def _safe_title(title):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", title).strip(" .") or "node"  # make titles safe for filenames


def _port_reference(reference, nodes, port_key, endpoint, wire_index):
    if not isinstance(reference, dict):
        raise ValueError(f"Wire {wire_index} has an invalid {endpoint} reference")

    node_index = reference.get("node")  # read the node and port ids saved for this endpoint
    port_index = reference.get("port")
    if (
        not isinstance(node_index, int)
        or isinstance(node_index, bool)
        or not 0 <= node_index < len(nodes)
    ):
        raise ValueError(f"Wire {wire_index} has an invalid {endpoint} node index")

    ports = nodes[node_index]["nIO"][port_key]  # select input or output count for validation
    if (
        not isinstance(port_index, int)
        or isinstance(port_index, bool)
        or not 0 <= port_index < ports
    ):
        raise ValueError(f"Wire {wire_index} has an invalid {endpoint} port index")

    return node_index, port_index  # return the validated graph coordinates


def _node_function_source(script_path):
    source = script_path.read_text(encoding="utf-8")  # load the node's editable function
    tree = ast.parse(source, filename=str(script_path))  # inspect its top-level declarations
    run_functions = [
        statement
        for statement in tree.body
        if isinstance(statement, ast.FunctionDef) and statement.name == "run"
    ]
    if len(run_functions) != 1:
        raise ValueError(f"{script_path} must define exactly one top-level run(inputs) function")
    if any(
        isinstance(statement, ast.AsyncFunctionDef) and statement.name == "run"
        for statement in tree.body
    ):
        raise ValueError(f"{script_path} must define run(inputs) as a regular function")
    if any(
        isinstance(statement, ast.ImportFrom) and statement.module == "__future__"
        for statement in tree.body
    ):
        raise ValueError(f"{script_path} cannot use top-level __future__ imports")

    lines = source.splitlines()
    removed_lines = set()  # track shared-helper imports that are embedded separately
    for statement in tree.body:
        if isinstance(statement, ast.ImportFrom) and statement.module == "global":
            removed_lines.update(range(statement.lineno, statement.end_lineno + 1))
        elif isinstance(statement, ast.ImportFrom) and any(
            alias.name == "*" for alias in statement.names
        ):
            raise ValueError(
                f"{script_path} cannot use star imports except from scripts/global.py"
            )

    return "\n".join(
        line for line_number, line in enumerate(lines, start=1)
        if line_number not in removed_lines
    ).strip()  # keep the user's code while omitting redundant imports


def _topological_order(nodes, wires):
    incoming = [[] for _ in nodes]  # map each node input to its source output
    dependencies = [set() for _ in nodes]  # track which nodes must run first
    indegree = [0 for _ in nodes]  # count unresolved upstream nodes
    connected_inputs = set()  # ensure an input has at most one source

    for wire_index, wire in enumerate(wires):
        if not isinstance(wire, dict):
            raise ValueError(f"Wire {wire_index} is invalid")
        target_node, target_port = _port_reference(
            wire.get("input"), nodes, 0, "input", wire_index
        )  # resolve the receiving input
        source_node, source_port = _port_reference(
            wire.get("output"), nodes, 1, "output", wire_index
        )  # resolve the supplying output

        input_key = (target_node, target_port)  # identify this input across all wires
        if input_key in connected_inputs:
            raise ValueError(
                f"Input port {target_port} on node {target_node} has multiple wires"
            )
        connected_inputs.add(input_key)
        incoming[target_node].append((target_port, source_node, source_port))

        if target_node not in dependencies[source_node]:
            dependencies[source_node].add(target_node)
            indegree[target_node] += 1  # count each node dependency only once

    ready = deque(index for index, count in enumerate(indegree) if count == 0)  # start with nodes that have no dependencies
    order = []
    while ready:
        source_node = ready.popleft()  # take the next runnable node
        order.append(source_node)
        for target_node in sorted(dependencies[source_node]):
            indegree[target_node] -= 1
            if indegree[target_node] == 0:
                ready.append(target_node)  # unlock nodes whose dependencies are complete

    if len(order) != len(nodes):
        cycle_nodes = [
            f"{nodes[index]['title']} (ID {nodes[index].get('ID', index)})"
            for index, count in enumerate(indegree)
            if count > 0
        ]
        raise ValueError("Graph contains a cycle involving: " + ", ".join(cycle_nodes))  # cycles cannot be run in dependency order

    return order, incoming


def _generate_source(nodes, order, incoming, scripts_directory, global_path):
    global_source = global_path.read_text(encoding="utf-8")  # include shared helpers in the standalone output
    source_lines = []
    if global_source.strip():
        source_lines.extend([global_source.rstrip(), ""])

    for node_index, node in enumerate(nodes):
        node_id = node.get("ID", node_index)
        script_path = scripts_directory / f"{_safe_title(node['title'])}-{node_id}.py"  # locate this node's editable script
        if not script_path.is_file():
            raise FileNotFoundError(
                f"Missing script for node {node['title']!r} (ID {node_id}): {script_path}"
            )
        function_source = _node_function_source(script_path)

        source_lines.extend([
            f"def _build_node_{node_index}():",
            f'    __name__ = "_compiled_node_{node_index}"',
            textwrap.indent(function_source, "    "),
            "    return run",
            f"_compiled_node_{node_index} = _build_node_{node_index}()",
            "",
        ])  # isolate each script's helpers and give its run function a unique name

    source_lines.extend(["def run_graph():", "    _node_outputs = {}"])  # begin the generated graph runner
    for node_index in order:
        node = nodes[node_index]
        input_count, output_count = node["nIO"]
        source_lines.append(f"    _node_inputs_{node_index} = [None] * {input_count}")  # reserve a slot for each input
        for input_port, source_node, source_port in incoming[node_index]:
            source_lines.append(
                f"    _node_inputs_{node_index}[{input_port}] = "
                f"_node_outputs[{source_node}][{source_port}]"
            )  # copy the selected output into every connected input

        source_lines.append(
            f"    _node_result_{node_index} = "
            f"_compiled_node_{node_index}(_node_inputs_{node_index})"
        )  # execute this node after its upstream values are ready
        label = f"Node {node['title']!r} (ID {node.get('ID', node_index)})"
        source_lines.extend([
            f"    if not isinstance(_node_result_{node_index}, list):",
            f"        raise TypeError({(label + ' must return a list')!r})",
            f"    if len(_node_result_{node_index}) != {output_count}:",
            f"        raise ValueError({(label + f' must return {output_count} outputs')!r})",
            f"    _node_outputs[{node_index}] = _node_result_{node_index}",
        ])  # check output shape before making values available downstream

    source_lines.extend([
        "    return _node_outputs",
        "",
        'if __name__ == "__main__":',
        "    run_graph()",
        "",
    ])  # run the compiled graph when this file is launched directly
    return "\n".join(source_lines)


def compile_project(save_path=None, output_path=None):
    if save_path is None:
        save_path = PROJECT_DIRECTORY / "save.json"  # use the project save by default
    if output_path is None:
        output_path = PROJECT_DIRECTORY / "compiled.py"  # write the runnable result beside the project

    save_path = Path(save_path)
    output_path = Path(output_path)
    scripts_directory = PROJECT_DIRECTORY / "scripts"
    global_path = scripts_directory / "global.py"

    with save_path.open("r", encoding="utf-8") as save_file:  # load the latest saved graph
        project = json.load(save_file)

    nodes = project.get("nodes", [])
    wires = project.get("wires", [])
    if not isinstance(nodes, list) or not isinstance(wires, list):
        raise ValueError("The save file must contain node and wire lists")

    for node_index, node in enumerate(nodes):  # reject invalid port counts before resolving wires
        n_io = node.get("nIO")
        if (
            not isinstance(n_io, list)
            or len(n_io) != 2
            or any(
                not isinstance(count, int) or isinstance(count, bool) or count < 0
                for count in n_io
            )
        ):
            raise ValueError(f"Node {node_index} has invalid input/output counts")

    if not global_path.is_file():
        raise FileNotFoundError(f"Missing shared script file: {global_path}")

    order, incoming = _topological_order(nodes, wires)  # calculate execution order and input sources
    generated_source = _generate_source(
        nodes, order, incoming, scripts_directory, global_path
    )
    compile(generated_source, str(output_path), "exec")  # catch generated syntax errors before writing
    output_path.write_text(generated_source, encoding="utf-8")  # save the standalone program
    print(f"Compiled script: {output_path.resolve()}")
    return output_path


if __name__ == "__main__":
    compile_project()