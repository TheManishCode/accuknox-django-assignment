"""Tests for the iterable Rectangle.

The assignment only asks for iteration, so the exact shape and order of what is
yielded is what these tests pin down, along with the input validation a caller
would expect from a class that advertises length: int and width: int.
"""

from django.test import SimpleTestCase

from rectangle import Rectangle


class RectangleIterationTests(SimpleTestCase):
    def test_yields_length_then_width(self):
        self.assertEqual(list(Rectangle(5, 3)), [{"length": 5}, {"width": 3}])

    def test_each_item_is_a_single_key_dict(self):
        items = list(Rectangle(2, 9))

        self.assertEqual(len(items), 2)
        self.assertEqual(list(items[0].keys()), ["length"])
        self.assertEqual(list(items[1].keys()), ["width"])

    def test_values_match_the_constructor_arguments(self):
        rectangle = Rectangle(length=11, width=4)

        items = list(rectangle)
        self.assertEqual(items[0]["length"], 11)
        self.assertEqual(items[1]["width"], 4)

    def test_a_rectangle_can_be_iterated_more_than_once(self):
        rectangle = Rectangle(3, 8)

        self.assertEqual(list(rectangle), list(rectangle))
        self.assertEqual(list(rectangle), [{"length": 3}, {"width": 8}])

    def test_iteration_order_is_stable_with_equal_sides(self):
        self.assertEqual(list(Rectangle(4, 4)), [{"length": 4}, {"width": 4}])

    def test_iterating_a_for_loop_visits_both_sides(self):
        seen = []
        for side in Rectangle(6, 7):
            seen.append(next(iter(side.items())))

        self.assertEqual(seen, [("length", 6), ("width", 7)])


class RectangleValidationTests(SimpleTestCase):
    def test_zero_is_rejected(self):
        with self.assertRaises(ValueError):
            Rectangle(0, 5)
        with self.assertRaises(ValueError):
            Rectangle(5, 0)

    def test_negative_values_are_rejected(self):
        with self.assertRaises(ValueError):
            Rectangle(-1, 5)
        with self.assertRaises(ValueError):
            Rectangle(5, -1)

    def test_non_integers_are_rejected(self):
        for bad in ("5", 5.0, None, [5]):
            with self.subTest(value=bad):
                with self.assertRaises(TypeError):
                    Rectangle(bad, 5)

    def test_booleans_are_rejected_despite_being_ints(self):
        with self.assertRaises(TypeError):
            Rectangle(True, 5)

    def test_sides_are_read_only(self):
        rectangle = Rectangle(2, 3)

        with self.assertRaises(AttributeError):
            rectangle.length = 10
        with self.assertRaises(AttributeError):
            rectangle.width = 10

    def test_repr_shows_both_sides(self):
        self.assertEqual(repr(Rectangle(5, 3)), "Rectangle(length=5, width=3)")
