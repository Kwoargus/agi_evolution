"""Infrastructure: persistence adapters and repository implementations.

Infrastructure implements domain ports. It must not import runtime, cognition
or applications. Database drivers are imported lazily inside adapters.
"""
