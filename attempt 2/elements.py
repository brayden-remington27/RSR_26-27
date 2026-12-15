import pygame
from config import *
from typing import Any  # eg items: list[tuple[str, Any]]

class Element:
    def __init__(self, box: pygame.Rect):
        self.box = box
        
        self.hovered = self.box.collidepoint(pygame.mouse.get_pos())
        self.L_clicked = False
        self.R_clicked = False
    
    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.box.collidepoint(event.pos)        # update status if mouseover object
            if self.hovered:
                self.hovering()

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.box.collidepoint(event.pos):                   # not checking hovering to make sure -- mousedown can regester before motion
                if event.button == 1:                               # left click
                    self.L_clicked = True
                    self.L_clicking()                               # use the button functionality
                elif event.button == 3:                             # right click (3)
                    self.R_clicked = True
                    self.R_clicking()
        
        elif event.type == pygame.MOUSEBUTTONUP:
            self.unclicking()
            self.L_clicked = False
            self.R_clicked = False
    
    def hovering(self):
        pass
    
    def L_clicking(self):
        pass
    
    def R_clicking(self):
        pass
    
    def unclicking(self):
        pass
    
    def update(self):
        pass
    
    def draw(self, surface: pygame.Surface, fill: tuple[int,int,int], border: tuple[int,tuple[int,int,int]] = (0,(0,0,0)), radius: int=0):
        pygame.draw.rect(surface, fill, self.box, border_radius=radius)  # fill
        if border[0]:  # if there's a border
            pygame.draw.rect(surface, border[1], self.box, width=border[0], border_radius=radius)  # border
    
class Node(Element):
    def __init__(self, title: str, pos: tuple[int,int], color: tuple[int,int,int], nIO: tuple[int,int] = [0,0]):
        self.title = title
        self.color = color
        self.nIO = nIO
        
        self.text_surface = FONT.render(self.title, ANTIALIAS, TEXT_COLOR)
        
        # automatically define size from the text size
        self.size = (self.text_surface.get_width()+TEXT_BUFFER[0], self.text_surface.get_height()+TEXT_BUFFER[1])  # not needed beyond box init nor pos
        self.pos = pos
        
        super().__init__(pygame.Rect(self.pos, self.size))

        ## PORT MANAGEMENT ##
        self.in_ports = [Port((0,0), inp=True) for _ in range(1, self.nIO[0]+1)]  # 0,0 cuz they get updated later anyways
        self.out_ports = [Port((0,0)) for _ in range(1, self.nIO[1]+1)]

        self.b_color = tuple([((c - 30) % 256) for c in self.color])  # % 256 loops the vals back around which is neat
    
    def handle_event(self, event):
        super().handle_event(event)
        for i in self.in_ports: i.handle_event(event)  # handle the ports too
        for i in self.out_ports: i.handle_event(event)
        
    
    def draw(self, surface: pygame.Surface):
        for i in self.in_ports: i.draw(surface)  # draw the ports under the node
        for i in self.out_ports: i.draw(surface)
        
        super().draw(surface, self.color, (NODE_BORDER_WIDTH, self.b_color), NODE_BORDER_RADIUS)  # the buffer is already built in from before
        surface.blit(self.text_surface, self.text_surface.get_rect(center=self.box.center))  # title
    
    def update(self):  # for things that need to run constantly but aren't drawn nor triggered
        self.pos = self.box.topleft
        
        
        from main import menus
        if self.L_clicked:
            self.box.center = pygame.mouse.get_pos()
        
        for i in range(1, self.nIO[0]+1):
            self.in_ports[i-1].pos =  (((self.size[0]/self.nIO[0])*(i-0.5))+self.pos[0], self.pos[1])
            self.in_ports[i-1].update()
        for i in range(1, self.nIO[1]+1):
            self.out_ports[i-1].pos = (((self.size[0]/self.nIO[1])*(i-0.5))+self.pos[0], self.pos[1]+self.size[1])
            self.out_ports[i-1].update()
        
    def R_clicking(self):  # for dealing with dragging
        import main
        main.selected_node = self
        main.menus["rClick"].show(pygame.mouse.get_pos())

class Button(Element):
    def __init__(self, box: pygame.Rect, color: tuple[int,int,int], title: str=None, callback=None):
        super().__init__(box)
        
        self.callback = callback
        self.color = color
        self.title = title
        
        if self.title:
            self.text_surface = FONT.render(self.title, ANTIALIAS, TEXT_COLOR)
    
    def draw(self, surface, align="center"):
        super().draw(surface, self.color)
        if self.title:
            surface.blit(self.text_surface, self.text_surface.get_rect(center=self.box.center) if align=="center" 
                         else self.text_surface.get_rect(midleft=self.box.midleft))  # title
    
    def L_clicking(self):  # run the assigned function
        if self.callback:
            self.callback()

class Port(Element):
    def __init__(self, pos: tuple[int,int], inp=False):
        super().__init__(pygame.Rect((pos[0]-PORT_RADIUS,pos[1]-PORT_RADIUS), (2*PORT_RADIUS, 2*PORT_RADIUS)))  # puts pos at center of box
        self.pos = pos
        self.inp = inp
        
        self.connects = None  # only for input nodes, equals the port it is sourced from, limited to one
        
    
    def update(self):  # moves ports to follow node
        # I know this is inconsistent but it should be fine
        self.box = pygame.Rect((self.pos[0]-PORT_RADIUS,self.pos[1]-PORT_RADIUS), (2*PORT_RADIUS, 2*PORT_RADIUS))  # make it so that I only have to use pos, not box
        # in general, self.pos == self.box.center
    
    def draw(self, surface):
        #super().draw(surface, (255,0,255))  # bounding box debug
        pygame.draw.circle(surface, PORT_COLOR, self.pos, PORT_RADIUS)
    
    def L_clicking(self):
        import main
        
        #print("clicked")
        
        if self.inp:
            for wire in main.elements["wires"][:]:
                if wire.p1 is self:
                    if wire.defined and isinstance(wire.p2, Port) and wire.p2.connects is self:
                        wire.p2.connects = None
                    main.elements["wires"].remove(wire)

            main.connecting = self
            main.current_wire = Wire(self)
            main.elements["wires"].append(main.current_wire)
        else:  # if not input
            if main.connecting:  # currently drawn wire
                self.connects = main.connecting  # the current connection of this port
                main.connecting = None
                main.current_wire.defined = True  # stop the wire from following the mouse
                main.current_wire.p2 = self  # have it end at this port
            

class Menu(Element):
    def __init__(self, pos: tuple[int,int], items: list[tuple[str, Any]], hidden = False):  # items = [(name, callback)]
        self.items = [Button(pygame.Rect((pos[0], pos[1]+i*20), (60, 20)), MENU_COLOR, items[i][0], items[i][1]) for i in range(len(items))]
        self.width = max(
            60,
            max((item.text_surface.get_width() + 16 for item in self.items if item.title), default=60),
        )
        self.box = pygame.Rect(pos, (self.width, 20*len(self.items)))
        
        super().__init__(self.box)
        
        self.hidden = hidden
        if self.hidden:
            self.hide()

    def show(self, pos: tuple[int, int]):
        self.box.topleft = (pos[0] - 10, pos[1] - 10)
        self.hidden = False

    def hide(self):
        self.hidden = True
        self.box.topleft = (-self.box.width, -self.box.height)

    def handle_event(self, event):
        if self.hidden:
            return

        super().handle_event(event)
        if event.type == pygame.MOUSEMOTION and not self.hovered:
            self.hide()
            return

        for item in self.items:
            item.handle_event(event)  # run through each of the constituent buttons
        
    def draw(self, surface):
        if not self.hidden:
            super().draw(surface, MENU_COLOR)
            for i in self.items:
                i.draw(surface, "left")
    
    def update(self):
        for i in range(len(self.items)):
            self.items[i].box = pygame.Rect((self.box.topleft[0], self.box.topleft[1]+i*20), (self.width, 20))

class Wire:  #(Element):
    def __init__(self, p1, p2=None):
        self.p1 = p1
        self.p2 = p2 if p2 is not None else pygame.mouse.get_pos()
        self.defined = p2 is not None
        #print(self.p1)
    
    def update(self):
        if not self.defined:
            self.p2 = pygame.mouse.get_pos()
            #print(self.p2)
        else:
            self.p2  # TODO: Make it bend ig
    
    def draw(self, surface):
        pygame.draw.line(surface, WIRE_COLOR, self.p1.pos, self.p2.pos if self.defined else self.p2, WIRE_WIDTH)