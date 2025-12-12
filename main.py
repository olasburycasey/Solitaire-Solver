"""Python Solitaire Solving Simulation
Created by Owen Lasbury-Casey
"""
import set_up_game
from process_cards import Deck
from start_game import simulate_game
from bfs_solver import build_state_tree, extract_solution_path

def print_intro() -> None:
    print("\n" + "=" * 40)
    print("Welcome to the Solitaire Solving Simulation")
    print("=" * 40)

def main() -> None:
    print_intro()
    file_path = input("Type the file you would like to import: ")
    try:
        with open(file_path, "r") as file:
            deck = Deck(file.read())
            deck.process_deck()
            deck.process_cards()
            set_up_game.setup(deck)
            # Run simulation first
            simulate_game(deck)

    except FileNotFoundError:
        print("File not found")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
