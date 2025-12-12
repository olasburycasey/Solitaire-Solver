from typing import List, Dict

SUIT_MAP = {"H": 0, "D": 1, "C": 2, "S": 3}
COLOR_MAP = {"H": "red", "D": "red", "C": "black", "S": "black"}
RANK_VALUES = {
    "A": 1, "J": 11, "Q": 12, "K": 13,
    **{str(i): i for i in range(2, 11)}
}

class Card:
    def __init__(self, card_string: str):
        self.suit: str = card_string[-1].upper()
        if self.suit not in SUIT_MAP:
            raise ValueError(f"Invalid suit: {self.suit}")
        self.suit_number: int = SUIT_MAP[self.suit]

        self.rank: str = card_string[:-1].upper()
        if self.rank not in RANK_VALUES:
            raise ValueError(f"Invalid rank: {self.rank}")
        self.value: int = RANK_VALUES[self.rank]

        self.flipped: bool = False
        self.color: str = COLOR_MAP[self.suit]

    def __str__(self) -> str:
        return f"{self.rank} of {self.suit}"

class Deck:
    def __init__(self, deck_string: str):
        self.deck_strings: List[str] = deck_string.split()
        self.cards: List[Card] = []

        # Core piles
        self.tableau: List[List[Card]] = []        # 7 tableau piles
        self.waste_pile: List[Card] = []           # All remaining cards not in tableau
        self.foundations: Dict[str, List[Card]] = {s: [] for s in SUIT_MAP}  # 4 foundations

        # Optional tracking
        self.move_history: List[str] = []
        self.draw_count: int = 0

    def __iter__(self):
        return iter(self.tableau)

    def process_deck(self) -> None:
        self.cards = [Card(cs) for cs in self.deck_strings]

    def process_cards(self) -> None:
        """Deal cards to tableau piles; remaining cards go to waste_pile."""
        card_index = 0
        for pile_size in range(1, 8):
            end_index = card_index + pile_size
            pile = self.cards[card_index:end_index]
            self.tableau.append(pile)
            card_index = end_index

        # Everything else goes to waste_pile
        self.waste_pile = self.cards[card_index:]

    def flip_tableau(self) -> None:
        """Flip all but the top card in each tableau pile."""
        for pile in self.tableau:
            for card in pile[:-1]:
                card.flipped = True
            if pile:
                pile[-1].flipped = False  # top card is always up

    def print_state(self) -> None:
        print("\n--- Tableau Setup ---")
        for i, pile in enumerate(self.tableau):
            card_strings = [f"{card} ({'down' if card.flipped else 'up'})" for card in pile]
            print(f"Pile {i + 1} ({len(pile)} cards): {card_strings}")

        print("\n--- Waste Pile ---")
        print(f"{len(self.waste_pile)} cards: {[str(card) for card in self.waste_pile]}")
        print("----------------------")

        print("\n--- Foundations ---")
        for suit, pile in self.foundations.items():
            print(f"{suit}: {[str(card) for card in pile]}")
