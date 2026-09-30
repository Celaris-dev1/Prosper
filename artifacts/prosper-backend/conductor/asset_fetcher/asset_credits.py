"""
Asset Credits Writer

Generates ASSET_CREDITS.md with proper attributions for CC-BY assets.
"""

from pathlib import Path
from typing import List
from collections import defaultdict

from .asset_result import AssetResult


class AssetCredits:
    """Generates asset credits file"""

    def __init__(self, output_path: str = "ASSET_CREDITS.md"):
        self.output_path = Path(output_path)
        self.cc0_assets = defaultdict(list)  # pack_name -> [entity_ids]
        self.cc_by_assets = defaultdict(list)  # attribution -> [entity_ids]
        self.cc0_sources = {}  # pack_name -> source url

    def add_result(self, result: AssetResult):
        """Add an asset result to the credits"""
        if result.license == "CC0":
            self.cc0_assets[result.pack_name].append(result.entity_id)
            self.cc0_sources[result.pack_name] = result.source_url
        elif result.license in ["CC-BY 3.0", "CC-BY 4.0"]:
            self.cc_by_assets[result.attribution].append(result.entity_id)

    def generate_credits_file(self):
        """Generate the ASSET_CREDITS.md file"""
        content = "# Asset Credits\n\n"
        content += "The following assets were sourced from the internet under open licenses.\n\n"

        # CC0 section
        content += "## CC0 (No attribution required, included for transparency)\n"
        if self.cc0_assets:
            for pack_name, entity_ids in sorted(self.cc0_assets.items()):
                src = self.cc0_sources.get(pack_name, "")
                content += f"\n- {pack_name}{' (' + src + ')' if src else ''} — used for: {', '.join(sorted(entity_ids))}"
        else:
            content += "\nNo CC0 assets used."

        # CC-BY section
        content += "\n\n## CC-BY 3.0\n"
        if self.cc_by_assets:
            for attribution, entity_ids in sorted(self.cc_by_assets.items()):
                content += f"\n- {attribution}"
                content += f"\n  Used for: {', '.join(sorted(entity_ids))}"
        else:
            content += "\nNo CC-BY assets used."

        # Write to file
        self.output_path.write_text(content)
        return self.output_path

    def clear(self):
        """Clear all collected credits"""
        self.cc0_assets.clear()
        self.cc_by_assets.clear()