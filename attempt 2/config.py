import pygame, json, os

#------------------------------------------#
#                 VARIABLES                #
#------------------------------------------#


## WINDOW ##
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 800
BACKGROUND_COLOR = (30,40,50)

## TEXT ##
FONT = pygame.font.SysFont("Arial", 16, bold=True)
ANTIALIAS = True
TEXT_COLOR = (255,255,255)
TEXT_BUFFER = (20,20)  # TOP/BOTTOM

## NODES ##
NODE_BORDER_WIDTH = 3
NODE_BORDER_RADIUS = 4
NODE_BORDER_COLOR_OFFSET = 30

## PORT ##
PORT_RADIUS = 6
PORT_COLOR = (150, 150, 150)

## MENUS ##
MENU_COLOR = (15,20,25)

## WIRES ##
WIRE_COLOR = (255,255,255)
WIRE_WIDTH = 3


## PROJECT ##
SAVE_FILE = "attempt 2/save.json"

#------------------------------------------#
#                 FUNCTIONS                #
#------------------------------------------#

def save(nodes, wires):  # should be able to extrapolate everything from the nodes
    input_ports = {}
    output_ports = {}
    for node_index, node in enumerate(nodes):
        for port_index, port in enumerate(node.in_ports):
            input_ports[port] = {"node": node_index, "port": port_index}
        for port_index, port in enumerate(node.out_ports):
            output_ports[port] = {"node": node_index, "port": port_index}

    nodesSave = {
        "nodes": [
            {
                "ID": i,
                "title": nodes[i].title,
                "box": tuple(nodes[i].box),
                "color": nodes[i].color,
                "nIO": nodes[i].nIO,
            }
        for i in range(len(nodes))
        ],

        "wires": [
            {
                "input": input_ports[wire.p1],
                "output": output_ports[wire.p2],
            }
            for wire in wires
            if wire.defined
        ]
    }
    
    with open(SAVE_FILE, "w", encoding="utf-8") as file:  # push to the file
        json.dump(nodesSave, file, indent=4)
    
    print("Saved!")

def load():
    from elements import Node, Wire
    if os.path.exists(SAVE_FILE):
        with open(SAVE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
    else:
        data = {
            "nodes": [], 
            "wires": []
        }
    
    nodes = [
            Node(i["title"], (i["box"][0], i["box"][1]), i["color"], i["nIO"])
        for i in data["nodes"]
        ]
    
    wires = []
    for wire_data in data.get("wires", []):
        input_ref = wire_data["input"]
        output_ref = wire_data["output"]
        input_port = nodes[input_ref["node"]].in_ports[input_ref["port"]]
        output_port = nodes[output_ref["node"]].out_ports[output_ref["port"]]
        wires.append(Wire(input_port, output_port))
        output_port.connects = input_port
    
    return {
        "nodes": nodes,
        "wires": wires
    }

def makeNode():
    from elements import Node
    name = input("Name of the node: ")
    if name == "q" or name == "exit" or name == "quit":
        return None
    nin = int(input("Number of inputs: "))
    nout = int(input("Number of outputs: "))
    r = int(input("R val: "))
    g = int(input("G val: "))
    b = int(input("B val: "))
    
    return Node(name, (100,100), (r,g,b), [nin,nout])
    