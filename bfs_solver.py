from collections import deque
import copy
from process_cards import Deck, SUIT_MAP, Card

class TreeNode:
    def __init__(self, deck_state, parent=None, move_desc=None):
        self.state = deck_state
        self.parent = parent
        self.move = move_desc
        self.children = []
        self.is_leaf = False

class Graph:
    def __init__(self):
        self.adj = {}  # state -> list of (next_state, move_desc)

    def add_edge(self, state, next_state, move_desc):
        if state not in self.adj:
            self.adj[state] = []
        self.adj[state].append((next_state, move_desc))

def deck_state(deck: Deck):
    tableau_state = tuple(tuple(card.rank + card.suit for card in pile) for pile in deck.tableau)
    waste_state = tuple(card.rank + card.suit for card in deck.waste_pile)
    foundations_state = tuple(tuple(card.rank + card.suit for card in deck.foundations[s]) for s in SUIT_MAP)
    return (tableau_state, waste_state, foundations_state)

def is_solved(deck: Deck):
    return sum(len(deck.foundations[s]) for s in SUIT_MAP) == 52

def generate_next_moves(deck: Deck):
    next_decks = []

    def copy_deck(d):
        return copy.deepcopy(d)

    # Tableau and waste pile sources
    sources = [('tableau', p) for p in deck.tableau] + [('waste', deck.waste_pile)]

    for source_name, pile in sources:
        if not pile:
            continue

        card = pile[-1]
        foundation = deck.foundations[card.suit]

        # Move to foundation
        if (not foundation and card.value == 1) or (foundation and foundation[-1].value == card.value - 1):
            new_deck = copy_deck(deck)
            if source_name == 'tableau':
                idx = deck.tableau.index(pile)
                new_deck.tableau[idx].pop()
            else:
                new_deck.waste_pile.pop()
            new_deck.foundations[card.suit].append(card)
            move_desc = f"Move {card} to foundation from {source_name}"
            next_decks.append((new_deck, move_desc))

    # Move between tableau piles
    for i, src_pile in enumerate(deck.tableau):
        if not src_pile:
            continue
        card = src_pile[-1]
        for j, dst_pile in enumerate(deck.tableau):
            if i == j:
                continue
            if dst_pile:
                top_card = dst_pile[-1]
                if top_card.color != card.color and top_card.value == card.value + 1:
                    new_deck = copy_deck(deck)
                    new_deck.tableau[i].pop()
                    new_deck.tableau[j].append(card)
                    move_desc = f"Move {card} from tableau {i+1} to tableau {j+1}"
                    next_decks.append((new_deck, move_desc))
            else:
                if card.value == 13:
                    new_deck = copy_deck(deck)
                    new_deck.tableau[i].pop()
                    new_deck.tableau[j].append(card)
                    move_desc = f"Move King {card} from tableau {i+1} to empty tableau {j+1}"
                    next_decks.append((new_deck, move_desc))

    return next_decks

def build_state_tree(initial_deck: Deck):
    visited = set()
    root = TreeNode(deck_state(initial_deck))
    queue = deque([(root, initial_deck)])
    visited.add(root.state)

    while queue:
        node, deck = queue.popleft()

        next_moves = generate_next_moves(deck)
        if not next_moves:
            node.is_leaf = True
            continue

        for next_deck, move_desc in next_moves:
            next_state = deck_state(next_deck)
            if next_state not in visited:
                visited.add(next_state)
                child_node = TreeNode(next_state, parent=node, move_desc=move_desc)
                node.children.append(child_node)
                queue.append((child_node, next_deck))
                if is_solved(next_deck):
                    child_node.is_leaf = True

    return root

def tree_to_graph(root: TreeNode):
    graph = Graph()
    queue = deque([root])
    while queue:
        node = queue.popleft()
        for child in node.children:
            graph.add_edge(node.state, child.state, child.move)
            queue.append(child)
    return graph

def extract_solution_path(leaf: TreeNode):
    path = []
    node = leaf
    while node.parent:
        path.append(node.move)
        node = node.parent
    path.reverse()
    return path
