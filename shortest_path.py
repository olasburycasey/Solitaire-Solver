from collections import deque

def find_shortest_solution(root, is_solved_func):
    """Return list of moves leading to solved deck"""
    queue = deque([(root, [])])
    visited = set()
    visited.add(root.state)

    while queue:
        node, path = queue.popleft()
        if node.is_leaf and is_solved_func(node):
            return path
        for child in node.children:
            if child.state not in visited:
                visited.add(child.state)
                queue.append((child, path + [child.move]))
    return []
