"""Layered AGI bot stack.

Only the new ``Bot/Mind/Body/Skills`` implementation lives here. Legacy
modules stay in the repository root packages until they are removed.

Layer order:
    domain -> perception / knowledge -> cognition -> runtime -> applications
    infrastructure implements domain ports.
"""
