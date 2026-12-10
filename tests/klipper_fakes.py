from __future__ import annotations


class FakeExcludeObject:
    """Stands in for klipper's exclude_object, holding the objects a print defined."""

    def __init__(self) -> None:
        self.objects: list[dict] = []

    def define(self, *polygons: list[list[float]]) -> None:
        self.objects = [
            {"name": f"PART{index}", "polygon": polygon}
            for index, polygon in enumerate(polygons)
        ]

    def get_status(self, eventtime: float) -> dict[str, list[dict]]:
        return {"objects": self.objects}


class FakePrinter:
    def __init__(self) -> None:
        self.exclude_object = FakeExcludeObject()

    def load_object(self, config: FakeConfig, name: str) -> FakeExcludeObject:
        return self.exclude_object


class FakeConfig:
    """A config section holding only the options a test sets."""

    def __init__(self) -> None:
        self.printer = FakePrinter()
        self.options: dict[str, float] = {}

    def get_printer(self) -> FakePrinter:
        return self.printer

    def getfloat(self, option: str, default: float, **bounds: float) -> float:
        return self.options.get(option, default)
