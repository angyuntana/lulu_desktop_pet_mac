from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .assets import AssetManager
from .controller import PetController
from .herd import PetHerd
from .paths import resource_path
from .pet_window import PetWindow
from .settings import SettingsStore
from .tray import TrayController


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("水豚噜噜")
    app.setQuitOnLastWindowClosed(False)

    settings_store = SettingsStore(resource_path("config", "settings.json"))
    settings = settings_store.load()
    assets = AssetManager(resource_path("assets", "manifest.json"))

    def make_pet() -> PetWindow:
        current = settings_store.load()
        controller = PetController(assets, current.speech_interval_seconds, current.contract_name)
        return PetWindow(controller, current, settings_store)

    herd = PetHerd(make_pet, resource_path("config", "pets.json"))
    herd.start()
    tray = TrayController(herd.primary)

    tray.show()
    exit_code = app.exec()
    tray.hide()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
