import argparse
import json

from tools import convert


def test_identical_factory_images_are_archived_for_each_device(tmp_path, monkeypatch):
    factory_dir = tmp_path / "factory"
    image = tmp_path / "gd32_flash.bin"
    data = (
        (0x20001038).to_bytes(4, "little") + (0x08000101).to_bytes(4, "little") + bytes(65536 - 8)
    )
    image.write_bytes(data)
    monkeypatch.setattr(convert, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(convert, "FACTORY_DIR", factory_dir)
    monkeypatch.setattr(convert, "FACTORY_IMAGE", image)
    convert.archive_dump("first", "")
    monkeypatch.setattr(convert, "device_uid", lambda: "second")
    monkeypatch.setattr(convert, "rdp_state", lambda: (convert.NO, "protected"))

    def fake_dump(*args, **kwargs):
        image.write_bytes(data)
        return 0, ""

    monkeypatch.setattr(convert, "_run_streaming", fake_dump)
    assert convert.stage_dump(argparse.Namespace()) == 0
    assert (factory_dir / "gd32-second.bin").read_bytes() == data
    assert json.loads((factory_dir / "gd32-second.json").read_text())["uid"] == "second"
    assert convert.dump_state()[0] == convert.OK
    assert convert.dump_provenance(data, "first")["uid"] == "first"
    assert convert.dump_provenance(data, "second")["uid"] == "second"


def test_other_device_backup_is_not_trusted_without_own_archive(tmp_path, monkeypatch):
    image = tmp_path / "gd32_flash.bin"
    image.write_bytes(
        (0x20001038).to_bytes(4, "little") + (0x08000101).to_bytes(4, "little") + bytes(65536 - 8)
    )
    monkeypatch.setattr(convert, "FACTORY_DIR", tmp_path / "factory")
    monkeypatch.setattr(convert, "FACTORY_IMAGE", image)
    convert.archive_dump("first", "")
    monkeypatch.setattr(convert, "device_uid", lambda: "second")
    assert convert.dump_state()[0] == convert.NO


def test_fresh_invalid_dump_is_not_archived(tmp_path, monkeypatch):
    image = tmp_path / "gd32_flash.bin"
    monkeypatch.setattr(convert, "FACTORY_DIR", tmp_path / "factory")
    monkeypatch.setattr(convert, "FACTORY_IMAGE", image)
    monkeypatch.setattr(convert, "device_uid", lambda: "second")
    monkeypatch.setattr(convert, "rdp_state", lambda: (convert.NO, "protected"))

    def fake_dump(*args, **kwargs):
        image.write_bytes(bytes(65536))
        return 0, ""

    monkeypatch.setattr(convert, "_run_streaming", fake_dump)
    assert convert.stage_dump(argparse.Namespace()) == 1
    assert not (tmp_path / "factory" / "gd32-second.bin").exists()
