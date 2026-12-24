"""Roster of the named 高一（3）班 characters (v4: 4 x 4 = 16 seats; v5: richer, gender-readable models).

Every classmate + the teacher lives in their own folder 角色/<名字>/ (角色/<名字>/<名字>.blend),
dressed from the 路人 base (角色/路人/路人.blend: NPC_Base / RIG_NPC / NPC_* actions).
思艺 keeps her own folder 角色/思艺/.

* GRID_COLS x GRID_ROWS = 4 x 4 seats.  Column index 0..3 -> x COL_X = [-43, -26, 26, 43]
  (index 3 = window-most = "left" in the overview cutaway view); row 0..3 -> desk front
  DESK_FRONT = [-24, 8, 40, 72] (row 3 = back row = "bottom").
* 思艺 sits bottom-left  -> col 3, row 3 (x = 43, back row).
* Her deskmate (same double desk, col 2, row 3) is the girl 林伊伊.
* 8 boys + 7 girls = 15 students, + 思艺 = 16 seats, + 1 teacher 沈知夏 = 17 characters.

v5 style keys read by scripts/build_classmates.py (all optional):
  fringe    bang style   boys: crop / side / straight / messy / soft / curtain
                         girls: side / straight / see_through / air   (teacher: None -> own swept bangs)
  eye_style calm / sharp (boys)  |  round (girls)
  eye       iris colour        lip   lip colour      blush  cheek colour (girls; boys only if set)
  bottom_type "pants" | "skirt" (girls; skirt => knee socks + mary-jane / loafer)
  skirt     skirt colour       socks  knee-sock colour (girls with skirt)
  clip      star / bar / headband (girls hair accessory; colour = accent)
  tie       necktie colour (cardigan boys)           patch  hoodie chest patch colour
  track_stripe  True => classic school track-pants side stripes (hoodie / sporty looks)
  tuft      True => little cowlick / top tuft (buzz / messy short hair)
"""

SIYI_NAME = "思艺"
SIYI_SEAT = (3, 3)            # col, row  -> window side, back row = bottom-left in overview
DESKMATE_NAME = "林伊伊"       # girl, same double desk (col 2, row 3)
TEACHER_NAME = "沈知夏"

# name, gender, seat (col, row), cfg (keys understood by build_classmates.py)
STUDENTS = [
    # ---- row 0 (front) ----
    ("罗杰",   "m", (0, 0), dict(
        style="buzz", fringe="crop", tuft=True, hair="#2B2630", top="#A8DCC4", bottom="#4E6A94",
        outfit="polo", shoe="#F5F0E8", sole="#EFE9DF", accent="#A8DCC4", eye="#2C2533",
        lip="#B86B5E", cuff="#FFF7EA")),
    ("陈宇航", "m", (1, 0), dict(
        style="short", fringe="side", hair="#4A362F", top="#F6D98E", bottom="#4E6A94",
        outfit="cardigan", shoe="#8B6C52", sole="#F5EFE4", glasses=True, tie="#4E6A94",
        accent="#4E6A94", eye="#2C2533", lip="#B86B5E")),
    ("苏晓彤", "f", (2, 0), dict(
        style="bob", fringe="side", hair="#7A4E36", top="#F7C8DA", bottom="#6F8FB8",
        outfit="hoodie", shoe="#F5F0E8", sole="#FFF7EA", cuff="#F7C8DA", accent="#F7A8B8",
        bottom_type="pants", track_stripe=True, clip="star", patch="#FFF7EA",
        eye="#3B2A2E", lip="#E07896", blush="#FBC3D2")),
    ("唐可欣", "f", (3, 0), dict(
        style="ponytail", fringe="air", hair="#2B2630", top="#A3C9EC", bottom="#4E6A94",
        outfit="polo", shoe="#8B6C52", sole="#FFF7EA", accent="#F9E2A2", bottom_type="skirt",
        skirt="#4E6A94", socks="#FFF7EA", cuff="#FFF7EA",
        eye="#2C2533", lip="#E8847A", blush="#FBC3D2")),
    # ---- row 1 ----
    ("顾言",   "m", (0, 1), dict(
        style="buzz", fringe="crop", tuft=False, hair="#4A362F", top="#F9E2A2", bottom="#8B6C52",
        outfit="hoodie", shoe="#4A4653", sole="#F5F0E8", cuff="#F9E2A2", accent="#FFF1DA",
        track_stripe=True, eye="#2C2533", lip="#B86B5E", patch=None)),
    ("赵明远", "m", (1, 1), dict(
        style="short", fringe="straight", hair="#2B2630", top="#BFD9B0", bottom="#55637A",
        outfit="polo", shoe="#F5F0E8", sole="#EFE9DF", accent="#A9DCC6", eye="#2C2533",
        lip="#B86B5E", cuff="#FFF7EA")),
    ("许星然", "f", (2, 1), dict(
        style="buns", fringe="see_through", hair="#4A362F", top="#F9E2A2", bottom="#C8B08A",
        outfit="cardigan", shoe="#8B6C52", sole="#F5EFE4", accent="#F7A8B8", bottom_type="skirt",
        skirt="#C8B08A", socks="#FFF7EA", eye="#4A3330", lip="#E07896", blush="#FBC3D2")),
    ("何雨桐", "f", (3, 1), dict(
        style="bob", fringe="straight", hair="#2B2630", top="#D2C3EE", bottom="#6E6584",
        outfit="cardigan", shoe="#F5F0E8", sole="#EFE9DF", glasses=True, accent="#E4DAF6",
        bottom_type="pants", clip="headband", eye="#3A2B45", lip="#D9738F", blush="#FBC3D2")),
    # ---- row 2 ----
    ("沈嘉树", "m", (0, 2), dict(
        style="short", fringe="messy", hair="#4A362F", top="#A3C9EC", bottom="#4E6A94",
        outfit="polo", shoe="#F5F0E8", sole="#EFE9DF", accent="#4E6A94", eye="#2C2533",
        lip="#B86B5E", cuff="#FFF7EA")),
    ("陆思远", "m", (1, 2), dict(
        style="short", fringe="curtain", eye_style="sharp", hair="#2B2630", top="#FFF1DA",
        bottom="#55637A", outfit="polo", shoe="#4A4653", sole="#F5F0E8", glasses=True,
        accent="#55637A", eye="#2C2533", lip="#B86B5E", cuff="#FFF7EA")),
    ("王梓涵", "f", (2, 2), dict(
        style="ponytail", fringe="side", hair="#7A4E36", top="#BFD9B0", bottom="#8B6C52",
        outfit="hoodie", shoe="#F5F0E8", sole="#FFF7EA", accent="#A9DCC6", cuff="#BFD9B0",
        bottom_type="skirt", skirt="#8B6C52", socks="#FFF7EA", patch="#FFF7EA",
        eye="#3B2A2E", lip="#E8847A", blush="#FBC3D2")),
    ("李诗雨", "f", (3, 2), dict(
        style="bob", fringe="see_through", hair="#4A362F", top="#F7C8DA", bottom="#6F8FB8",
        outfit="polo", shoe="#F7C8DA", sole="#FFF7EA", accent="#FFF1DA", bottom_type="skirt",
        skirt="#6F8FB8", socks="#FFF7EA", clip="bar", cuff="#FFF7EA",
        eye="#3B2A2E", lip="#E07896", blush="#FBC3D2")),
    # ---- row 3 (back) ----
    ("张浩然", "m", (0, 3), dict(
        style="short", fringe="messy", tuft=True, hair="#5E4034", top="#F6B49E", bottom="#545060",
        outfit="hoodie", shoe="#4A4653", sole="#F5F0E8", cuff="#F6B49E", accent="#FFF1DA",
        track_stripe=True, eye="#2C2533", lip="#B86B5E", patch="#FFF1DA")),
    ("吴天宇", "m", (1, 3), dict(
        style="short", fringe="soft", hair="#2B2630", top="#A7BFD9", bottom="#545060",
        outfit="hoodie", shoe="#F5F0E8", sole="#EFE9DF", cuff="#A7BFD9", accent="#FFF7EA",
        track_stripe=True, eye="#2C2533", lip="#B86B5E")),
    ("林伊伊", "f", (2, 3), dict(
        style="twin_tails", fringe="see_through", hair="#7A4E36", top="#FFF1DA", bottom="#6F8FB8",
        outfit="polo", shoe="#F0B8C6", sole="#FFF7EA", accent="#F7A8B8", bottom_type="skirt",
        skirt="#6F8FB8", socks="#FFF7EA", cuff="#FFF7EA",
        eye="#4A3330", lip="#E07896", blush="#FBC3D2")),
]

TEACHER = dict(
    name=TEACHER_NAME, kind="teacher",
    cfg=dict(hair="#5C3B2E", top="#F3B58F", skirt="#B5806F", shoe="#7A5A4A", sole="#E9DCCB",
             skin="#FFE2D0", glasses=True, accent="#E8C36A", eye="#3B2A2A",
             lip="#C8647C", blush="#F6C2CE", cuff="#FFF7EA"),
)

# who is taking a nap on the big double desk (back row, door side)
SLEEPER_NAME = "吴天宇"
# who raises a hand to answer
RAISER_NAME = "唐可欣"


def cfg_by_name():
    out = {n: c for n, _g, _s, c in STUDENTS}
    out[TEACHER_NAME] = TEACHER["cfg"]
    return out


if __name__ == "__main__":
    names = [s[0] for s in STUDENTS]
    assert len(names) == len(set(names)) == 15, names
    assert len({s[2] for s in STUDENTS}) == 15
    seats = {s[2] for s in STUDENTS} | {SIYI_SEAT}
    assert len(seats) == 16 and all(0 <= c < 4 and 0 <= r < 4 for c, r in seats)
    dm = [s for s in STUDENTS if s[0] == DESKMATE_NAME][0]
    assert dm[1] == "f" and dm[2] == (SIYI_SEAT[0] - 1, SIYI_SEAT[1]), dm
    n_girls = sum(1 for s in STUDENTS if s[1] == "f")
    print("roster ok:", names, "+", SIYI_NAME, "+ teacher", TEACHER_NAME,
          "| boys", 15 - n_girls, "girls", n_girls)