"""Shared project paths for the Mute workspace.

Folder layout (角色 re-organisation):
  ROOT/
    角色/                                 everything that is a character
      思艺/                               protagonist package: 思艺.blend, renders/, exports/, textures/
      罗杰/ … 沈知夏/                     16 named classmates, one self-contained folder each:
                                            <名字>.blend, renders/<名字>.png,
                                            textures/<名字>_atlas.png, exports/<名字>.glb / .fbx
      路人/                               NPC base: 路人.blend, renders/, exports/
      renders/characters_sheet.png        4×4 cast contact sheet of the 16 named characters
    场景/                                  scene library (empty for now - assembled scenes go here)
    物品/                                  item library split out of the former classroom
      <物品名>/                            one self-contained folder per kind of object (50 items):
                                            <物品名>.blend, renders/<物品名>.png, textures/*.png (if textured)
      renders/items_sheet.png              item contact sheet (50 items, 5 columns)
    sheet/                                 set-level overview sheets
    scripts/                               reproducible pipeline (build_items.py + make_items_sheet.py build 物品/)
    主场景/voxel_characters.blend          master scene (思艺 + 路人 base)
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ROLES_DIR = os.path.join(ROOT, "角色")

SIYI_DIR = os.path.join(ROLES_DIR, "思艺")
LUREN_DIR = os.path.join(ROLES_DIR, "路人")

SIYI_BLEND = os.path.join(SIYI_DIR, "思艺.blend")
LUREN_BLEND = os.path.join(LUREN_DIR, "路人.blend")

SIYI_TEXTURES = os.path.join(SIYI_DIR, "textures")
SIYI_RENDERS = os.path.join(SIYI_DIR, "renders")
SIYI_EXPORTS = os.path.join(SIYI_DIR, "exports")

LUREN_RENDERS = os.path.join(LUREN_DIR, "renders")
LUREN_EXPORTS = os.path.join(LUREN_DIR, "exports")

ROLES_RENDERS = os.path.join(ROLES_DIR, "renders")
CHARACTER_SHEET = os.path.join(ROLES_RENDERS, "characters_sheet.png")

ITEMS_DIR = os.path.join(ROOT, "物品")
ITEMS_RENDERS = os.path.join(ITEMS_DIR, "renders")
ITEMS_SHEET = os.path.join(ITEMS_RENDERS, "items_sheet.png")
SCENES_DIR = os.path.join(ROOT, "场景")

SHEETS_DIR = os.path.join(ROOT, "sheet")
MASTER_DIR = os.path.join(ROOT, "主场景")
MASTER_BLEND = os.path.join(MASTER_DIR, "voxel_characters.blend")


# ----------------------------------------------------------------------------
# Per-named-character paths: 角色/<名字>/...
# ----------------------------------------------------------------------------
def character_dir(name):
    return os.path.join(ROLES_DIR, name)


def character_blend(name):
    return os.path.join(character_dir(name), name + ".blend")


def character_textures(name):
    return os.path.join(character_dir(name), "textures")


def character_renders(name):
    return os.path.join(character_dir(name), "renders")


def character_exports(name):
    return os.path.join(character_dir(name), "exports")