import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ESPHOME_BIN = REPO_ROOT / ".venv" / "bin" / "esphome"

# Test configs to validate
CONFIG_FILES = [
    "esphome/htram-sim.yaml",
    "esphome/htram-room-sim.yaml",
    "esphome/htram-base.yaml",
    "esphome/htram-quiet.yaml",
    "esphome/htram-living.yaml",
    "esphome/htram-bedroom.yaml",
    "esphome/htram-office.yaml",
    "esphome/htram-kids-1.yaml",
    "esphome/htram-kids-2.yaml",
    "esphome/htram-403366.yaml",
]


@pytest.mark.parametrize("config_rel_path", CONFIG_FILES)
def test_esphome_config_validity(config_rel_path):
    config_path = REPO_ROOT / config_rel_path
    assert config_path.exists(), f"Config file not found: {config_path}"

    cmd = [str(ESPHOME_BIN), "config", str(config_path)]
    result = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True)
    assert result.returncode == 0, (
        f"Validation failed for {config_rel_path}:\n"
        f"STDOUT:\n{result.stdout[-1000:]}\n"
        f"STDERR:\n{result.stderr[-1000:]}"
    )
    output = result.stdout + "\n" + result.stderr
    assert "Configuration is valid!" in output


def test_prod_profile_includes_shared_room_features():
    config = (REPO_ROOT / "esphome" / "htram-prod.yaml").read_text(encoding="utf-8")
    assert "core: !include htram-core.yaml" in config
    assert "dashboard: !include features/room_dashboard.yaml" in config
    assert "alert: !include features/alert.yaml" in config
    assert "alarm: !include features/alarm.yaml" in config
    assert "timer: !include features/timer.yaml" in config
    assert "ha: !include features/ha.yaml" in config
    assert "silence: !include" not in config


@pytest.mark.parametrize(
    ("config_name", "firmware_asset"),
    [
        ("htram-living.yaml", "htram-living.bin"),
        ("htram-bedroom.yaml", "htram-bedroom.bin"),
        ("htram-office.yaml", "htram-office.bin"),
        ("htram-kids-1.yaml", "htram-kids-1.bin"),
        ("htram-kids-2.yaml", "htram-kids-2.bin"),
    ],
)
def test_room_profiles_keep_room_specific_ota_identity(config_name, firmware_asset):
    config = (REPO_ROOT / "esphome" / config_name).read_text(encoding="utf-8")
    assert f'ota_firmware_asset: "{firmware_asset}"' in config
    assert "prod: !include htram-prod.yaml" in config
    assert "silence: !include" not in config


def test_base_profile_does_not_import_optional_ha_feature():
    config = (REPO_ROOT / "esphome" / "htram-base.yaml").read_text(encoding="utf-8")
    assert "features/ha.yaml" not in config
    assert "name_add_mac_suffix: true" in config


def test_403366_inherits_prod_with_its_own_identity():
    config = (REPO_ROOT / "esphome" / "htram-403366.yaml").read_text(encoding="utf-8")
    assert "name: htram-403366" in config
    assert 'area: "Дитяча 1"' in config
    assert 'dashboard_pixel: "true"' in config
    assert 'ota_firmware_asset: "htram-403366.bin"' in config
    assert "prod: !include htram-prod.yaml" in config


def test_retired_device_configs_are_removed():
    retired = (
        "htram.yaml",
        "htram-9436b0.yaml",
        "htram-954f48.yaml",
        "htram-c1da24.yaml",
    )
    for config_name in retired:
        assert not (REPO_ROOT / "esphome" / config_name).exists()


def test_room_dashboard_has_no_alert_status_tile():
    dashboard = (REPO_ROOT / "esphome/features/room_dashboard.yaml").read_text(encoding="utf-8")
    assert "ui_dashboard_status" not in dashboard
    assert "ui_dashboard_alert_title" not in dashboard


def test_offline_status_assets_use_the_pocket_coordinates():
    config = (REPO_ROOT / "esphome" / "core-ui.yaml").read_text(encoding="utf-8")
    assert 'pocket_status_x: "180"' in config
    assert 'pocket_status_y: "76"' in config
    assert "x: ${pocket_status_x}" in config
    assert "y: ${pocket_status_y}" in config
    assert "id(htram_core)->send_draw_cached_asset(" in config
    assert "id(htram_core)->send_clear_cached_asset(" in config
    assert config.count("${pocket_status_x}, ${pocket_status_y}") >= 5
    assert "16, 12" not in config
