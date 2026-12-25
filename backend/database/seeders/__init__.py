"""Synthetic development seeders package."""

__all__ = ["SeederSafetyError", "seed_dev_data"]


def __getattr__(name: str):
    if name in __all__:
        from . import dev_seeder

        return getattr(dev_seeder, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
