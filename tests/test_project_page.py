"""The project page: every link inside it has to lead somewhere."""

import re
from pathlib import Path

DOCS = Path(__file__).parents[1] / "docs"
SITE = "https://hoang-luan-le.github.io/energy-predictive-maintenance/"
PAGE = (DOCS / "index.html").read_text(encoding="utf-8")


def test_menu_links_point_to_a_section():
    links = re.findall(r'href="#([\w-]+)"', PAGE)
    assert links
    assert not [name for name in links if f'id="{name}"' not in PAGE]


def test_fonts_and_images_exist():
    files = re.findall(r"url\((fonts/[^)]+)\)", PAGE) + re.findall(rf'content="{SITE}([^"]+)"', PAGE)
    assert len(files) == 5
    assert not [name for name in files if not (DOCS / name).is_file()]
