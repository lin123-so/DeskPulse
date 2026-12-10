import json

import pytest

from deskpulse.config import DEFAULT_THEME_ID, Settings, SettingsStore, bundled_theme_root
from deskpulse.theme import (
    TIER_COMPACT,
    TIER_LARGE,
    TIER_STANDARD,
    Palette,
    ThemeRegistry,
    UIScale,
    load_theme,
    widget_stylesheet,
)


@pytest.fixture
def registry(tmp_path):
    return ThemeRegistry(pack_root=tmp_path / "themes", builtin_root=bundled_theme_root())


def test_builtin_theme_is_available_and_default(registry):
    themes = registry.ordered()

    assert themes[0].id == DEFAULT_THEME_ID
    assert registry.errors == []
    assert registry.get("missing").id == DEFAULT_THEME_ID


def _write_pack(root, theme_id, name="测试主题", card="#101010", drop_image=None):
    folder = root / theme_id
    folder.mkdir(parents=True)
    for state in ("cool", "normal", "hot"):
        if state != drop_image:
            (folder / f"{state}.png").write_bytes((bundled_theme_root() / DEFAULT_THEME_ID / f"{state}.png").read_bytes())
    (folder / "theme.json").write_text(
        json.dumps({"format": 1, "name": name, "palette": {"card": card, "accent": "#FF0000"}}),
        encoding="utf-8",
    )
    return folder


def test_pack_next_to_program_is_loaded_and_can_replace_default(tmp_path):
    packs = tmp_path / "themes"
    _write_pack(packs, "custom", card="#F0F0F0")
    _write_pack(packs, DEFAULT_THEME_ID, name="替换默认")
    registry = ThemeRegistry(pack_root=packs, builtin_root=bundled_theme_root())

    assert registry.errors == []
    assert registry.get("custom").name == "测试主题"
    assert registry.get("custom").palette.light
    assert registry.get(DEFAULT_THEME_ID).name == "替换默认"
    assert registry.ordered()[0].id == DEFAULT_THEME_ID


def test_broken_packs_are_skipped_and_reported(tmp_path):
    packs = tmp_path / "themes"
    _write_pack(packs, "no-image", drop_image="hot")
    (packs / "no-json").mkdir(parents=True)
    (packs / "bad-format").mkdir(parents=True)
    (packs / "bad-format" / "theme.json").write_text('{"format": 99, "name": "x"}', encoding="utf-8")
    registry = ThemeRegistry(pack_root=packs, builtin_root=bundled_theme_root())

    assert set(registry.themes) == {DEFAULT_THEME_ID}
    assert len(registry.errors) == 3
    assert any("no-image" in error for error in registry.errors)


def test_palette_derives_contrasting_surfaces_from_card_color():
    dark = Palette.from_dict({"card": "#101010", "accent": "#112233", "metrics": {"cpu": "#ABCDEF", "bogus": "#000000"}})
    light = Palette.from_dict({"card": "#FAFAFA", "accent": "not-a-color"})

    assert not dark.light and light.light
    assert dark.metric_color("cpu") == "#ABCDEF"
    assert dark.metric_color("memory") == "#55C6D9"
    assert dark.metric_color("bogus") == "#112233"
    assert light.accent == "#7772E2"
    assert "rgba(0, 0, 0" in light.panel
    assert "rgba(255, 255, 255" in dark.panel
    assert dark.state_color("hot") != light.state_color("hot")


def test_scale_tiers_and_limits():
    assert UIScale(69).tier == TIER_COMPACT and UIScale(69).percent == 70
    assert UIScale(99).tier == TIER_COMPACT
    assert UIScale(100).tier == TIER_STANDARD
    assert UIScale(129).tier == TIER_STANDARD
    assert UIScale(300).tier == TIER_LARGE and UIScale(300).percent == 200
    assert UIScale(70).px(76) == 53
    assert UIScale(70).font(10) == 8
    assert UIScale(200).font(18) == 36
    assert UIScale(100).font(10) == 10


def test_stylesheet_uses_theme_colors_and_scale():
    palette = Palette.from_dict({"card": "#123456", "text": "#FEDCBA", "accent": "#0AFF0A"})
    stylesheet = widget_stylesheet(palette, UIScale(150))

    assert "#123456" in stylesheet
    assert "#FEDCBA" in stylesheet
    assert "#0AFF0A" in stylesheet
    assert "border-radius: 21px" in stylesheet


def test_settings_round_trip(tmp_path):
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    expected = Settings(opacity=72, selected_nic="Ethernet", selected_disk="D:\\", x=120, y=80)
    expected.theme = "whale"
    expected.scale = 140
    expected.temp_source = "estimate"
    expected.cool_below = 45.0
    expected.hot_from = 85.0

    assert store.save(expected)
    assert store.load() == expected


def test_new_settings_are_clamped_and_bad_values_ignored():
    settings = Settings.from_dict({"scale": 999, "temp_source": "nonsense", "cool_below": "x", "hot_from": -5})
    assert settings.scale == 200
    assert settings.temp_source == "auto"
    assert settings.cool_below == 50.0
    assert settings.hot_from == 55.0
    assert Settings.from_dict({"scale": "wide", "theme": ""}).scale == 100
    assert Settings.from_dict({"theme": ""}).theme == DEFAULT_THEME_ID
