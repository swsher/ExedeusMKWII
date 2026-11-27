# defines a graphics object for the handling of exploration visualizations
# drawings limited to 60 fps
# excess draw calls are discarded

# in the future maybe update granularity

import pygame

class GraphicsManager:

    def __init__(self, minimumGameX, minimumGameY, maximumGameX, maximumGameY, windowX=1000, windowY=1000):

        pygame.init()
        self.screen = pygame.display.set_mode((windowX, windowY), pygame.NOFRAME)
        self.lastDrawTime = pygame.time.get_ticks()
        self.densityMap = [[0 for i in range(windowX)] for j in range(windowY)]
    
    def draw(self):

        currentTime = pygame.time.get_ticks()
        if currentTime - self.lastDrawTime < 17: # limits to ~60 fps
            return
        
        self.lastDrawTime = currentTime

        self.screen.fill("white")

        # add rendering code

        pygame.display.flip()

    
    def __del__(self):
        
        pygame.quit()

def test():

    gm = GraphicsManager()
    while pygame.time.get_ticks() < 10000:
        gm.draw()

if __name__ == "__main__":
    test()
