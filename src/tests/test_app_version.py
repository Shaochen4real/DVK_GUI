"""The source tree and packaged applications report the same release number."""

from pathlib import Path

import src
from src.app_version import APP_VERSION, _read_version


def test_source_version_matches_installer():
    config = Path(__file__).resolve().parents[2] / "installer.iss"
    assert APP_VERSION == src.__version__
    assert f'#define MyAppVersion "{APP_VERSION}"' in config.read_text(encoding="utf-8-sig")


def test_prerelease_and_package_precedence(tmp_path):
    modules = tmp_path / "src"
    modules.mkdir()
    (tmp_path / "installer.iss").write_text(
        '#define MyAppVersion "1.2.0-test.6"\n', encoding="utf-8-sig"
    )
    assert _read_version(modules) == "1.2.0-test.6"
    # A distributed copy has its own fixed version, even inside another checkout.
    (modules / "DVK_VERSION").write_text("1.1.0-rc.2\n", encoding="ascii")
    assert _read_version(modules) == "1.1.0-rc.2"


def test_missing_or_invalid_version_does_not_prevent_launch(tmp_path):
    modules = tmp_path / "src"
    modules.mkdir()
    assert _read_version(modules) == "unknown"
    (modules / "DVK_VERSION").write_text("invalid", encoding="ascii")
    assert _read_version(modules) == "unknown"
