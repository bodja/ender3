import unittest

from purge_spot import PurgeSpot

from tests.klipper_fakes import FakeConfig


class PurgeSpotTests(unittest.TestCase):
    # a part placed diagonally, so its bounds reach every bed edge
    DIAGONAL = [
        [210.2, 6.8],
        [223.2, 19.8],
        [223.2, 20.6],
        [20.6, 223.2],
        [19.8, 223.2],
        [6.8, 210.2],
        [6.8, 209.4],
        [209.4, 6.8],
    ]
    CENTRED = [[90, 90], [140, 90], [140, 140], [90, 140]]

    def setUp(self) -> None:
        self.config = FakeConfig()
        self.objects = self.config.printer.exclude_object
        self.spot = PurgeSpot(self.config)

    def line(self) -> tuple:
        status = self.spot.get_status(0.0)
        return status["axis"], status["x"], status["y"], status["end"]

    def test_a_centred_print_purges_in_front_of_it(self) -> None:
        self.objects.define(self.CENTRED)

        self.assertEqual(self.line(), ("X", 102.5, 70.0, 127.5))

    def test_a_diagonal_print_purges_on_the_free_front_edge(self) -> None:
        self.objects.define(self.DIAGONAL)

        self.assertEqual(self.line(), ("X", 105.0, 5.0, 130.0))

    def test_a_print_filling_the_front_edge_purges_along_the_left_edge(self) -> None:
        self.objects.define([[4, 4], [226, 4], [226, 226]])

        self.assertEqual(self.line()[:2], ("Y", 5.0))

    def test_the_line_never_goes_between_two_parts(self) -> None:
        # the 60 mm gap would fit the line, but travels between the parts cross it
        self.objects.define(
            [[4, 4], [80, 4], [80, 100], [4, 100]],
            [[140, 4], [226, 4], [226, 100], [140, 100]],
        )

        self.assertEqual(self.line()[:2], ("Y", 5.0))

    def test_the_snap_travel_stays_off_the_bed_clips(self) -> None:
        self.objects.define([[200, 100], [226, 100], [226, 150], [200, 150]])

        snap_end = self.line()[3] + self.spot.get_status(0.0)["snap_travel"]

        self.assertLessEqual(snap_end, self.spot.bed_size - self.spot.bed_inset)

    def test_a_print_covering_the_bed_leaves_no_line(self) -> None:
        self.objects.define([[2, 2], [228, 2], [228, 228], [2, 228]])

        self.assertEqual(self.line()[0], "")

    def test_a_bed_too_small_for_the_line_leaves_no_line(self) -> None:
        self.config.options["bed_size"] = 40.0
        spot = PurgeSpot(self.config)
        self.objects.define([[2, 2], [38, 2], [38, 38], [2, 38]])

        self.assertEqual(spot.get_status(0.0)["axis"], "")

    def test_unlabelled_objects_purge_in_the_front_left_corner(self) -> None:
        self.assertEqual(self.line(), ("X", 5.0, 5.0, 30.0))

    def test_the_line_is_placed_again_only_for_new_objects(self) -> None:
        self.objects.define(self.DIAGONAL)
        first = self.spot.get_status(0.0)

        repeated = self.spot.get_status(1.0)
        self.objects.define(self.CENTRED)
        replaced = self.spot.get_status(2.0)

        self.assertIs(repeated, first)
        self.assertEqual(replaced["y"], 70.0)
