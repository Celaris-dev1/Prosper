from .services import DesignService
from .models import Genre, DesignSpec


class DesignAPI:
    """High-level API for design generation."""

    def __init__(self):
        self._service = DesignService()

    def get_design(self, genre: str) -> dict:
        """Return design spec as dict for a genre string."""
        try:
            genre_enum = Genre(genre.lower())
        except ValueError:
            raise ValueError(f"Unknown genre: {genre}. Valid genres: {[g.value for g in Genre]}")
        spec = self._service.generate_design(genre_enum)
        return self._spec_to_dict(spec)

    def _spec_to_dict(self, spec: DesignSpec) -> dict:
        return {
            "genre": spec.genre.value,
            "palette": {
                "primary": spec.palette.primary,
                "secondary": spec.palette.secondary,
                "accent": spec.palette.accent,
                "background": spec.palette.background,
                "text": spec.palette.text,
                "danger": spec.palette.danger,
                "success": spec.palette.success,
                "warning": spec.palette.warning,
                "extra": spec.palette.extra,
            },
            "hud": {
                "score_position": list(spec.hud.score_position),
                "lives_position": list(spec.hud.lives_position),
                "health_position": list(spec.hud.health_position),
                "weapon_position": list(spec.hud.weapon_position),
                "minimap_position": list(spec.hud.minimap_position),
                "font_size_scale": spec.hud.font_size_scale,
            },
            "typography": {
                "font_family": spec.typography.font_family,
                "base_size": spec.typography.base_size,
                "heading_size": spec.typography.heading_size,
                "subheading_size": spec.typography.subheading_size,
                "body_size": spec.typography.body_size,
                "weight_normal": spec.typography.weight_normal,
                "weight_bold": spec.typography.weight_bold,
            },
            "asset_prompts": {
                "ship": spec.asset_prompts.ship,
                "enemy": spec.asset_prompts.enemy,
                "background": spec.asset_prompts.background,
                "projectile": spec.asset_prompts.projectile,
                "explosion": spec.asset_prompts.explosion,
                "powerup": spec.asset_prompts.powerup,
            },
        }