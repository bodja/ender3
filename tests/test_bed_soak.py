import unittest

from bed_soak import BedSoak

from tests.klipper_fakes import FakeConfig, FakeHeater


class BedSoakTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = FakeConfig("bed_soak")
        self.soak = BedSoak(self.config)
        self.heater = FakeHeater(target=60.0)
        self.soak.heater = self.heater

    def hold_power(self, seconds: int, power: float) -> None:
        self.heater.power = power
        for _ in range(seconds):
            self.soak._sample(0.0)

    def settled_reports(self) -> list[str]:
        responses = self.config.printer.gcode.responses
        return [message for message in responses if "settled after" in message]

    def test_a_steady_bed_reports_settling(self) -> None:
        self.hold_power(150, 0.40)

        self.assertEqual(len(self.settled_reports()), 1)

    def test_a_power_wobble_after_settling_does_not_report_again(self) -> None:
        self.hold_power(150, 0.40)
        # a falling block mean resets the hold, then the power steadies again
        self.hold_power(60, 0.30)
        self.hold_power(150, 0.30)

        self.assertEqual(len(self.settled_reports()), 1)

    def test_a_new_target_reports_again(self) -> None:
        self.hold_power(150, 0.40)
        self.heater.target = 70.0
        self.hold_power(1, 0.40)
        self.hold_power(150, 0.50)

        self.assertEqual(len(self.settled_reports()), 2)
