def _build_node_0():
    __name__ = "_compiled_node_0"
    def run(inputs: list) -> list:
        # 0x3 inputs and outputs
        return [3,4,5]
    return run
_compiled_node_0 = _build_node_0()

def _build_node_1():
    __name__ = "_compiled_node_1"
    def run(inputs: list) -> list:
        out = 1
        for i in inputs:
            out *= i
        return [out]
    return run
_compiled_node_1 = _build_node_1()

def _build_node_2():
    __name__ = "_compiled_node_2"
    def run(inputs: list) -> list:
        print(inputs[0])
        return [None] * 0
    return run
_compiled_node_2 = _build_node_2()

def run_graph():
    _node_outputs = {}
    _node_inputs_0 = [None] * 0
    _node_result_0 = _compiled_node_0(_node_inputs_0)
    if not isinstance(_node_result_0, list):
        raise TypeError("Node 'in' (ID 0) must return a list")
    if len(_node_result_0) != 3:
        raise ValueError("Node 'in' (ID 0) must return 3 outputs")
    _node_outputs[0] = _node_result_0
    _node_inputs_1 = [None] * 3
    _node_inputs_1[0] = _node_outputs[0][0]
    _node_inputs_1[1] = _node_outputs[0][1]
    _node_inputs_1[2] = _node_outputs[0][2]
    _node_result_1 = _compiled_node_1(_node_inputs_1)
    if not isinstance(_node_result_1, list):
        raise TypeError("Node 'times' (ID 1) must return a list")
    if len(_node_result_1) != 1:
        raise ValueError("Node 'times' (ID 1) must return 1 outputs")
    _node_outputs[1] = _node_result_1
    _node_inputs_2 = [None] * 1
    _node_inputs_2[0] = _node_outputs[1][0]
    _node_result_2 = _compiled_node_2(_node_inputs_2)
    if not isinstance(_node_result_2, list):
        raise TypeError("Node 'print' (ID 2) must return a list")
    if len(_node_result_2) != 0:
        raise ValueError("Node 'print' (ID 2) must return 0 outputs")
    _node_outputs[2] = _node_result_2
    return _node_outputs

if __name__ == "__main__":
    run_graph()
