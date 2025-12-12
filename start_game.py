from copy import deepcopy
import sys

# Increase recursion safety if you have deep searches (optional)
# import sys
# sys.setrecursionlimit(10000)

# -----------------------------
# Card
# -----------------------------
class Card:
    def __init__(self, rank: int, suit: int, face_down: bool = True):
        # rank: 1..13 (A=1, J=11, Q=12, K=13)
        # suit: 0..3 (h,d,c,s)
        self.rank = rank
        self.suit = suit
        self.face_down = face_down

    def __repr__(self):
        r = {1: "A", 11: "J", 12: "Q", 13: "K"}.get(self.rank, str(self.rank))
        s = {0: "h", 1: "d", 2: "c", 3: "s"}[self.suit]
        return f"{r}{s}{'?' if self.face_down else ''}"

    def color(self):
        # red suits 0,1; black suits 2,3
        return 0 if self.suit in (0, 1) else 1


# -----------------------------
# Helpers: parse rank/suit strings
# -----------------------------
def rank_str_to_value(rank_str: str) -> int:
    r = rank_str.upper()
    if r == "A":
        return 1
    if r == "J":
        return 11
    if r == "Q":
        return 12
    if r == "K":
        return 13
    if r.isdigit():
        return int(r)
    raise ValueError(f"Unknown rank: {rank_str}")


def suit_char_to_value(ch: str) -> int:
    c = ch.lower()
    if c == "h":
        return 0
    if c == "d":
        return 1
    if c == "c":
        return 2
    if c == "s":
        return 3
    raise ValueError(f"Unknown suit: {ch}")


def parse_card(token: str, face_up_if_last=False) -> Card:
    token = token.strip()
    if not token:
        raise ValueError("Empty token")
    suit = token[-1]
    rank_part = token[:-1]
    rank = rank_str_to_value(rank_part)
    suit_v = suit_char_to_value(suit)
    # default face_down True, caller will mark last card face_up when building piles
    return Card(rank, suit_v, face_down=not face_up_if_last)


# -----------------------------
# GameState
# -----------------------------
class GameState:
    def __init__(self, tableau=None, foundations=None, waste=None, stock=None):
        # tableau: list of 7 lists (each list of Card)
        self.tableau = tableau if tableau is not None else [[] for _ in range(7)]
        # foundations: list of 4 lists (one per suit) — we will map suits to foundations by index 0..3
        self.foundations = foundations if foundations is not None else [[] for _ in range(4)]
        # waste: list (top is last)
        self.waste = waste if waste is not None else []
        # stock: list (top is last, draw moves pop from stock to waste)
        self.stock = stock if stock is not None else []

    def copy(self):
        return deepcopy(self)

    def serialize(self):
        """
        Unique representation for visited set: includes tableau, foundations, waste, stock.
        Represent cards as tuples (rank, suit, face_down_int).
        """
        t = tuple(tuple((c.rank, c.suit, 1 if c.face_down else 0) for c in pile) for pile in self.tableau)
        f = tuple(tuple((c.rank, c.suit) for c in pile) for pile in self.foundations)  # face-up by definition
        w = tuple((c.rank, c.suit) for c in self.waste)
        s = tuple((c.rank, c.suit) for c in self.stock)
        return (t, f, w, s)

    def all_tableau_face_up(self) -> bool:
        for pile in self.tableau:
            for card in pile:
                if card.face_down:
                    return False
        return True

    # -----------------------------
    # Legal move generation
    # Returns list of move tuples. Move tuple structure:
    # ("flip", tableau_index)
    # ("draw",)  - draw from stock to waste
    # ("w->f",) - move waste top to foundation
    # ("w->t", dest_tableau_index)
    # ("t->f", src_tableau_index)
    # ("t->t", src_tableau_index, src_card_index, dest_tableau_index)
    # -----------------------------
    def get_legal_moves(self):
        moves = []

        # 1) Flip top face-down tableau cards
        for i, pile in enumerate(self.tableau):
            if pile and pile[-1].face_down:
                moves.append(("flip", i))

        # 2) Draw from stock to waste
        if self.stock:
            moves.append(("draw",))

        # 3) Moves using waste top card (single-card moves)
        if self.waste:
            wcard = self.waste[-1]
            # waste -> foundation
            dest_found = self._can_place_on_foundation(wcard)
            if dest_found is not None:
                moves.append(("w->f", dest_found))
            # waste -> tableau
            for d in range(7):
                if self._can_place_on_tableau(wcard, d):
                    moves.append(("w->t", d))

        # 4) Moves from tableau piles
        for src in range(7):
            pile = self.tableau[src]
            if not pile:
                continue
            # single card from top to foundation
            top = pile[-1]
            if not top.face_down:
                dest_found = self._can_place_on_foundation(top)
                if dest_found is not None:
                    moves.append(("t->f", src))
            # sequences starting from any face-up index
            # We allow moving sequence starting at index j (0..len-1) if that card is face-up
            for j in range(len(pile)):
                if pile[j].face_down:
                    continue
                moving_seq_first = pile[j]
                # attempt move sequence to each dest tableau
                for dest in range(7):
                    if dest == src:
                        continue
                    if self._can_place_sequence_on_tableau(moving_seq_first, dest):
                        moves.append(("t->t", src, j, dest))
                # (no need to check multiple j's if top card only; but we include all face-up starts)

        # Note: we do not implement moves from foundation back to tableau here (rarely needed for revealing)
        # but could be added if desired.

        return moves

    # Helper: can place single card on foundation? Return foundation index (0..3) or None
    def _can_place_on_foundation(self, card: Card):
        # foundation index is suit (0..3) — using that mapping
        idx = card.suit
        dest = self.foundations[idx]
        if not dest:
            # empty foundation: only Ace allowed
            if card.rank == 1:
                return idx
            return None
        else:
            top_rank = dest[-1].rank
            if card.rank == top_rank + 1:
                return idx
            return None

    # Helper: can place single card onto tableau pile dest?
    def _can_place_on_tableau(self, card: Card, dest_idx: int):
        dest = self.tableau[dest_idx]
        if not dest:
            # only King allowed on empty tableau
            return card.rank == 13
        top = dest[-1]
        # must be opposite color and descending by one
        return (top.color() != card.color()) and (top.rank == card.rank + 1)

    # Helper: can place a sequence whose first card is 'card' onto tableau dest?
    def _can_place_sequence_on_tableau(self, first_card: Card, dest_idx: int):
        # identical logic as single-card placement regarding the first card
        return self._can_place_on_tableau(first_card, dest_idx)

    # -----------------------------
    # perform_move: applies move in-place on this GameState
    # -----------------------------
    def perform_move(self, move):
        op = move[0]
        if op == "flip":
            _, pile_idx = move
            pile = self.tableau[pile_idx]
            if pile and pile[-1].face_down:
                pile[-1].face_down = False
            else:
                raise RuntimeError("Illegal flip")
        elif op == "draw":
            # draw from stock to waste: pop top of stock -> append to waste (face_up)
            if not self.stock:
                raise RuntimeError("Illegal draw")
            card = self.stock.pop()
            card.face_down = False
            self.waste.append(card)
        elif op == "w->f":
            _, found_idx = move
            if not self.waste:
                raise RuntimeError("Illegal w->f")
            card = self.waste[-1]
            # validate
            allowed = self._can_place_on_foundation(card)
            if allowed != found_idx:
                raise RuntimeError("Illegal w->f target")
            self.foundations[found_idx].append(self.waste.pop())
        elif op == "w->t":
            _, dest = move
            if not self.waste:
                raise RuntimeError("Illegal w->t")
            card = self.waste[-1]
            if not self._can_place_on_tableau(card, dest):
                raise RuntimeError("Illegal w->t placement")
            self.tableau[dest].append(self.waste.pop())
        elif op == "t->f":
            _, src = move
            pile = self.tableau[src]
            if not pile:
                raise RuntimeError("Illegal t->f empty")
            card = pile[-1]
            allowed = self._can_place_on_foundation(card)
            if allowed is None:
                raise RuntimeError("Illegal t->f")
            self.foundations[allowed].append(pile.pop())
            # flip new top if any
            if pile and pile[-1].face_down:
                pile[-1].face_down = False
        elif op == "t->t":
            _, src, idx, dest = move
            pile = self.tableau[src]
            if idx < 0 or idx >= len(pile):
                raise RuntimeError("Illegal t->t index")
            if pile[idx].face_down:
                raise RuntimeError("Illegal t->t starting on face-down")
            seq = pile[idx:]
            # validate sequence internal consistency: ranks must descend by 1 and alternate colors
            valid_seq = True
            for a, b in zip(seq, seq[1:]):
                if a.rank != b.rank + 1 or a.color() == b.color():
                    valid_seq = False
                    break
            if not valid_seq:
                raise RuntimeError("Illegal t->t sequence")
            # placement rule on dest
            if not self._can_place_sequence_on_tableau(seq[0], dest):
                raise RuntimeError("Illegal t->t placement")
            # perform move
            self.tableau[dest].extend(seq)
            del pile[idx:]  # remove moved sequence
            # flip new top if any
            if pile and pile[-1].face_down:
                pile[-1].face_down = False
        else:
            raise RuntimeError(f"Unknown op {op}")


# -----------------------------
# DFS until all tableau cards face-up
# -----------------------------
def dfs_until_all_face_up(state: GameState, visited=None, depth=0, verbose=False):
    if visited is None:
        visited = set()

    key = state.serialize()
    if key in visited:
        return None
    visited.add(key)

    if state.all_tableau_face_up():
        if verbose:
            print(f"Reached all face-up at depth {depth}")
        return depth

    moves = state.get_legal_moves()
    if not moves:
        return None

    # simple heuristic: try flips and foundation moves first to reveal cards quickly
    def move_priority(m):
        if m[0] == "flip":
            return 0
        if m[0] in ("w->f", "t->f"):
            return 1
        if m[0] == "draw":
            return 2
        return 3

    moves.sort(key=move_priority)

    for m in moves:
        new_state = state.copy()
        try:
            new_state.perform_move(m)
        except RuntimeError:
            continue
        result = dfs_until_all_face_up(new_state, visited, depth + 1, verbose)
        if result is not None:
            return result

    return None


# -----------------------------
# Input parsing: same format you used previously
#  - 7 lines: tableau piles (cards separated by spaces; last card is face-up)
#  - optional line: waste (cards separated by spaces, left-to-right, top is last)
#  - optional line: stock (cards separated by spaces, left-to-right, top is last)
# If waste/stock lines absent, they default to empty.
# -----------------------------
def parse_input_file(path: str) -> GameState:
    tableau = []
    with open(path, "r") as f:
        # read 7 tableau lines
        for _ in range(7):
            line = f.readline()
            if not line:
                tableau.append([])
                continue
            line = line.strip()
            if not line:
                tableau.append([])
                continue
            tokens = line.split()
            pile = []
            for i, tok in enumerate(tokens):
                # last token is face-up
                card = parse_card(tok, face_up_if_last=(i == len(tokens) - 1))
                pile.append(card)
            tableau.append(pile)

        # foundations start empty
        foundations = [[] for _ in range(4)]

        # attempt to read waste line
        waste_line = f.readline()
        if not waste_line:
            waste = []
        else:
            waste_line = waste_line.strip()
            if not waste_line:
                waste = []
            else:
                tokens = waste_line.split()
                waste = [parse_card(tok, face_up_if_last=True) for tok in tokens]

        # attempt to read stock line
        stock_line = f.readline()
        if not stock_line:
            stock = []
        else:
            stock_line = stock_line.strip()
            if not stock_line:
                stock = []
            else:
                tokens = stock_line.split()
                # we treat stock tokens left-to-right, top is last element
                stock = [parse_card(tok, face_up_if_last=False) for tok in tokens]

    return GameState(tableau=tableau, foundations=foundations, waste=waste, stock=stock)


# -----------------------------
# Small pretty-printer (debug)
# -----------------------------
def print_state(s: GameState):
    print("Tableau:")
    for i, p in enumerate(s.tableau):
        print(f"{i}: ", end="")
        print(" ".join(str(c) for c in p))
    print("Foundations:")
    for i, f in enumerate(s.foundations):
        print(f" {i}: ", " ".join(str(c) for c in f))
    print("Waste:", " ".join(str(c) for c in s.waste))
    print("Stock:", " ".join(str(c) for c in s.stock))
    print("-" * 40)


# -----------------------------
# Example usage
# -----------------------------
if __name__ == "__main__":
    if len(sys.argv) >= 2:
        path = sys.argv[1]
    else:
        path = input("File to import: ").strip()

    state = parse_input_file(path)
    print("Starting state:")
    print_state(state)

    moves_needed = dfs_until_all_face_up(state, visited=None, depth=0, verbose=True)
    if moves_needed is None:
        print("Could not reveal all cards (search exhausted).")
    else:
        print(f"All tableau cards face-up after {moves_needed} moves.")
