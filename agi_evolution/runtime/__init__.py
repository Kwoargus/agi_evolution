"""Runtime layer: agent aggregate, cognitive cycle and action executor.

Runtime may depend on domain, perception, cognition and knowledge. It must not
import applications. Submodules are imported explicitly to keep package
initialization free of cycles.
"""
