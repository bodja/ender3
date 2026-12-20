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


class FakeHeater:
    """A heater held at its target, drawing the power a test sets."""

    def __init__(self, target: float) -> None:
        self.target = target
        self.power = 0.0

    def get_status(self, eventtime: float) -> dict[str, float]:
        return {"target": self.target, "temperature": self.target, "power": self.power}


class FakeHeaters:
    def register_sensor(self, config: FakeConfig, sensor: object) -> None: ...


class FakeGCode:
    """Keeps what the printer said on the console."""

    def __init__(self) -> None:
        self.responses: list[str] = []

    def respond_info(self, message: str) -> None:
        self.responses.append(message)


class FakeReactor: ...


class FakePrinter:
    def __init__(self) -> None:
        self.exclude_object = FakeExcludeObject()
        self.heaters = FakeHeaters()
        self.gcode = FakeGCode()

    def load_object(
        self, config: FakeConfig, name: str
    ) -> FakeExcludeObject | FakeHeaters:
        return {"exclude_object": self.exclude_object, "heaters": self.heaters}[name]

    def lookup_object(self, name: str) -> FakeGCode:
        return {"gcode": self.gcode}[name]

    def get_reactor(self) -> FakeReactor:
        return FakeReactor()

    def register_event_handler(self, event: str, callback: object) -> None: ...


class FakeConfig:
    """A config section holding only the options a test sets."""

    def __init__(self, name: str = "section") -> None:
        self.printer = FakePrinter()
        self.name = name
        self.options: dict[str, float | str] = {}

    def get_printer(self) -> FakePrinter:
        return self.printer

    def get_name(self) -> str:
        return self.name

    def get(self, option: str, default: str) -> str:
        return str(self.options.get(option, default))

    def getint(self, option: str, default: int, **bounds: int) -> int:
        return int(self.options.get(option, default))

    def getfloat(self, option: str, default: float, **bounds: float) -> float:
        return float(self.options.get(option, default))
