import pygame, sys, re
from pathlib import Path
pygame.init()

from elements import *
from config import *
import threading



#------------------------------------------#
#                 LOAD/SAVE                #
#------------------------------------------#
saved_data = load()

nodes = saved_data["nodes"]
wires = saved_data["wires"]
selected_node = None
connecting = None
current_wire = None

def delete_connections():
    global connecting, current_wire, selected_node

    node = selected_node
    if node is None:
        return

    wires_to_remove = [
        wire for wire in elements["wires"]
        if wire.p1 in node.in_ports or wire.p2 in node.out_ports
    ]
    for wire in wires_to_remove:
        if wire.defined and isinstance(wire.p2, Port) and wire.p2.connects is wire.p1:
            wire.p2.connects = None
        elements["wires"].remove(wire)

    if connecting in node.in_ports:
        connecting = None
        current_wire = None

    selected_node = None
    menus["rClick"].hide()

def delete_node():
    node = selected_node
    if node is None:
        return

    delete_connections()
    elements["nodes"].remove(node)

def compile_current_project():
    save(nodes, wires)
    from compiler import compile_project
    compile_project(SAVE_FILE)

def modify_script():
    global selected_node

    node = selected_node
    if node is None:
        return

    node_id = nodes.index(node)
    safe_title = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", node.title).strip(" .") or "node"
    script_directory = Path(__file__).resolve().parent / "scripts"
    script_directory.mkdir(parents=True, exist_ok=True)
    script_path = script_directory / f"{safe_title}-{node_id}.py"

    input_count, output_count = node.nIO
    template = (
        "def run(inputs: list) -> list:\n"
        f"    # {input_count}x{output_count} inputs and outputs\n"
        f"    return [None] * {output_count}\n"
    )
    try:
        with script_path.open("x", encoding="utf-8") as script_file:
            script_file.write(template)
    except FileExistsError:
        pass

    print(f"Script path: {script_path}")
    selected_node = None
    menus["rClick"].hide()

buttons = {
    "save": Button(pygame.Rect(0, 0, 50, 50), (30, 50, 100), title="→]", callback=lambda: save(nodes, wires)),  # lambda lets me pass an arg into it as a callback. 
    "compile": Button(pygame.Rect(0, 50, 50, 50), (60, 80, 120), title="compile", callback=compile_current_project),
    "addNode": Button(pygame.Rect(0, 100, 50, 50), (40, 100, 40), title="+", callback=lambda: elements["nodes"].append(makeNode()))
}
menus = {
    "rClick": Menu((0,0), [
        ("Delete node", delete_node),
        ("Delete all connections", delete_connections),
        ("Modify script", modify_script),
        ], True),
}

elements = {
    "nodes": nodes,
    "wires": wires,  # TODO: implement into save via a node-connections var per node instance
    "buttons": buttons,
    "menus": menus
}

# init screen and clock
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pygame.time.Clock()


#------------------------------------------#
#                 MAIN LOOP                #
#------------------------------------------#
running = True
while running:
    
    screen.fill(BACKGROUND_COLOR)
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # events for all elements
        for node in elements["nodes"]:
            node.handle_event(event)
        
        for button in elements["buttons"].values():
            button.handle_event(event)
        
        for menu in elements["menus"].values():
            menu.handle_event(event)
        
        # for wire in elements["wires"]:
        #     wire.handle_event(event)
            
    
    # draw and update all elements
    for node in elements["nodes"]:
        node.update()
        node.draw(screen)
    
    for button in elements["buttons"].values():
        button.update()
        button.draw(screen)
        
    for menu in elements["menus"].values():
        menu.update()
        menu.draw(screen)
    
    for wire in elements["wires"]:
        wire.update()
        wire.draw(screen)

    # update display and tick
    pygame.display.flip()
    clock.tick(60)

# clean quit
pygame.quit()
sys.exit()