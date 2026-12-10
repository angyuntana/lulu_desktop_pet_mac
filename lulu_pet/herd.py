"""多只噜噜管理：同时显示多只噜噜，随时增减数量、分别或统一更换形象。"""
from __future__ import annotations

import json
import random
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QInputDialog, QMenu

from .menu_style import apply_lulu_menu_style

MAX_PETS = 30
COUNT_PRESETS = (1, 2, 3, 5, 8, 10, 15, 20)
DEFAULT_SKIN = "得瑟噜噜"


class PetHerd:
    def __init__(self, pet_factory, state_path: Path):
        self._pet_factory = pet_factory
        self._state_path = Path(state_path)
        self.pets: list = []
        self._loading = False

    # ---------- 启动 / 保存 ----------
    def start(self) -> None:
        skins = self._load_skins()
        self._loading = True
        try:
            for index, skin in enumerate(skins):
                self._create_pet(skin, scatter=index > 0)
        finally:
            self._loading = False
        self.save()

    @property
    def primary(self):
        return self.pets[0]

    @property
    def count(self) -> int:
        return len(self.pets)

    def skin_names(self) -> list[str]:
        return list(self.primary.skin_assets().keys()) if self.pets else [DEFAULT_SKIN]

    def save(self) -> None:
        if self._loading:
            return
        try:
            self._state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {"skins": [pet.skin_label() for pet in self.pets]}
            self._state_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def _load_skins(self) -> list[str]:
        try:
            data = json.loads(self._state_path.read_text(encoding="utf-8"))
            skins = [str(item) for item in data.get("skins", [])][:MAX_PETS]
        except (OSError, ValueError, AttributeError, TypeError):
            skins = []
        return skins or [DEFAULT_SKIN]

    # ---------- 增减 ----------
    def _create_pet(self, skin: str | None, *, scatter: bool = True):
        pet = self._pet_factory()
        pet.herd = self
        names = list(pet.skin_assets().keys())
        if skin not in names:
            skin = random.choice(names) if skin is None else DEFAULT_SKIN
        pet.set_skin(skin)
        if scatter:
            bounds = pet.motion.bounds
            span = max(1, bounds.width - pet.width())
            pet.motion.x = bounds.left + random.randint(0, span)
            pet.motion.start(pet.motion_random_mode())
            pet.move(int(pet.motion.x), int(pet.motion.y))
        self.pets.append(pet)
        if self.pets[0].isVisible() or len(self.pets) == 1:
            pet.show()
        return pet

    def add_pet(self, skin: str | None = None) -> None:
        if self.count >= MAX_PETS:
            return
        self._create_pet(skin)
        self.save()

    def remove_pet(self, pet=None) -> None:
        """送走一只噜噜。第一只（托盘图标所属）不会被销毁：改为让它接替最后一只的位置和形象。"""
        if self.count <= 1:
            return
        if pet is None or pet not in self.pets:
            pet = self.pets[-1]
        if pet is self.primary:
            last = self.pets[-1]
            pet.set_skin(last.skin_label())
            pet.motion.x, pet.motion.y = last.motion.x, last.motion.y
            pet.move(int(pet.motion.x), int(pet.motion.y))
            pet = last
        self.pets.remove(pet)
        pet.herd = None
        pet.retire()
        self.save()

    def set_count(self, target: int) -> None:
        target = max(1, min(MAX_PETS, int(target)))
        self._loading = True
        try:
            while self.count < target:
                self._create_pet(None)
            while self.count > target:
                self.remove_pet()
        finally:
            self._loading = False
        self.save()

    def ask_count(self) -> None:
        value, accepted = QInputDialog.getInt(None, "噜噜数量", f"想要几只噜噜？（1～{MAX_PETS}）", self.count, 1, MAX_PETS)
        if accepted:
            self.set_count(value)

    # ---------- 形象 ----------
    def set_all_skins(self, skin: str) -> None:
        self._loading = True
        try:
            for pet in self.pets:
                pet.set_skin(skin)
        finally:
            self._loading = False
        self.save()

    def randomize_skins(self) -> None:
        names = self.skin_names()
        self._loading = True
        try:
            for pet in self.pets:
                pet.set_skin(random.choice(names))
        finally:
            self._loading = False
        self.save()

    def sync_contract_name(self, source, contract_name: str) -> None:
        for pet in self.pets:
            if pet is not source:
                pet.apply_contract_name(contract_name)

    def toggle_all_visible(self) -> None:
        visible = any(pet.isVisible() for pet in self.pets)
        for pet in self.pets:
            pet.hide() if visible else pet.show()

    # ---------- 菜单 ----------
    def add_menu(self, menu: QMenu, pet=None) -> QMenu:
        """pet 为被右键点击的那只；托盘菜单传 None。"""
        later = lambda fn, *args: (lambda checked=False: QTimer.singleShot(0, lambda: fn(*args)))  # noqa: E731
        herd_menu = apply_lulu_menu_style(QMenu(f"噜噜数量（现在 {self.count} 只）", menu))
        add_action = herd_menu.addAction("再来一只", later(self.add_pet))
        add_action.setEnabled(self.count < MAX_PETS)
        if pet is not None:
            remove_action = herd_menu.addAction("送走这只", later(self.remove_pet, pet))
        else:
            remove_action = herd_menu.addAction("送走一只", later(self.remove_pet))
        remove_action.setEnabled(self.count > 1)
        herd_menu.addSeparator()
        for preset in COUNT_PRESETS:
            action = QAction(f"{preset} 只", herd_menu)
            action.setCheckable(True)
            action.setChecked(preset == self.count)
            action.triggered.connect(later(self.set_count, preset))
            herd_menu.addAction(action)
        herd_menu.addAction("自定义数量…", later(self.ask_count))
        menu.addMenu(herd_menu)

        all_menu = apply_lulu_menu_style(QMenu("全部噜噜换形象", menu))
        all_menu.addAction("每只随机", later(self.randomize_skins))
        all_menu.addSeparator()
        for name in self.skin_names():
            all_menu.addAction(name, later(self.set_all_skins, name))
        menu.addMenu(all_menu)
        return herd_menu
