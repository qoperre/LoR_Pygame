from .game import Game
from .states.menu import MenuState

def main():
    game = Game(1280, 720, "LoR-like MVP (pygame)")
    game.push(MenuState())
    game.run()

if __name__ == "__main__":
    main()
