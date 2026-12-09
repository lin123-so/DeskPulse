import json

from deskpulse.config import Settings, SettingsStore


def test_settings_round_trip(tmp_path):
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    expected = Settings(opacity=72, selected_nic="Ethernet", selected_disk="D:\\", x=120, y=80)

    assert store.save(expected)
    assert store.load() == expected
    assert json.loads(path.read_text(encoding="utf-8"))["opacity"] == 72


def test_invalid_settings_fall_back_to_defaults(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{broken", encoding="utf-8")
    store = SettingsStore(path)

    loaded = store.load()

    assert loaded == Settings()
    assert "配置读取失败" in store.last_error


def test_settings_are_clamped_and_unknown_keys_ignored():
    settings = Settings.from_dict({"opacity": 4, "unknown": "ignored", "x": "100"})

    assert settings.opacity == 30
    assert settings.x == 100
    assert not hasattr(settings, "unknown")
