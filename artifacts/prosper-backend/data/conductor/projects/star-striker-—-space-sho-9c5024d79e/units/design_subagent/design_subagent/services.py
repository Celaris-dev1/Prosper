from .models import AssetPrompt, ColorPalette, DesignSpec, Genre, HUDLayout, Typography


def generate_design_spec(
    genre: Genre,
    layout: HUDLayout,
    typography: Typography,
    palette: ColorPalette,
    title: str = "",
) -> DesignSpec:
    """Generate a design specification from the given components."""
    return DesignSpec(
        genre=genre,
        layout=layout,
        typography=typography,
        palette=palette,
        title=title,
    )


def generate_asset_prompt(design_spec: DesignSpec) -> AssetPrompt:
    """Generate an asset prompt from a design specification."""
    prompt = (
        f"Design asset for genre '{design_spec.genre.name}' with "
        f"layout grid {design_spec.layout.grid_columns} columns, "
        f"font {design_spec.typography.font_family}, "
        f"colors {design_spec.palette.primary}/{design_spec.palette.secondary}."
    )
    return AssetPrompt(prompt=prompt)


class DesignService:
    """High-level service for design generation."""

    def __init__(self) -> None:
        pass

    def create_design_spec(
        self,
        genre: Genre,
        layout: HUDLayout,
        typography: Typography,
        palette: ColorPalette,
        title: str = "",
    ) -> DesignSpec:
        return generate_design_spec(genre, layout, typography, palette, title)

    def create_asset_prompt(self, design_spec: DesignSpec) -> AssetPrompt:
        return generate_asset_prompt(design_spec)