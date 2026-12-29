# models/__init__.py

from legacy.models.reflex_module import ReflexModule
from legacy.models.instinct_module import InstinctModule
from legacy.models.gan import GAN, PatternEvaluator, PatternRepository
from legacy.models.instinct_gan import InstinctGAN

__all__ = [
    'ReflexModule',
    'InstinctModule',
    'GAN',
    'PatternEvaluator',
    'PatternRepository',
    'InstinctGAN',
]

