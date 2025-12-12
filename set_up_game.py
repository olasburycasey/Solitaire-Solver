from process_cards import Deck

def setup(deck: Deck) -> None:
    """Flip tableau cards and print deck state."""
    deck.flip_tableau()
    deck.print_state()