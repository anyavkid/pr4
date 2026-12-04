import unittest

from src.main import EvaluationError, translate


class Variant9Tests(unittest.TestCase):
    def test_decimal(self):
        self.assertEqual(translate("PI <- 3.14;"), {"PI": 3.14})

    def test_array(self):
        self.assertEqual(
            translate("DATA <- #(1.0 2.5 .75);"),
            {"DATA": [1.0, 2.5, 0.75]},
        )

    def test_constant_reference(self):
        self.assertEqual(
            translate("BASE <- 2.5; COPY <- ![BASE];"),
            {"BASE": 2.5, "COPY": 2.5},
        )

    def test_nested_arrays_and_reference(self):
        self.assertEqual(
            translate("A <- 1.0; B <- #(![A] #(2.0 3.0));"),
            {"A": 1.0, "B": [1.0, [2.0, 3.0]]},
        )

    def test_unknown_reference(self):
        with self.assertRaises(EvaluationError):
            translate("A <- ![MISSING];")

    def test_duplicate(self):
        with self.assertRaises(EvaluationError):
            translate("A <- 1.0; A <- 2.0;")

    def test_cycle(self):
        with self.assertRaises(EvaluationError):
            translate("A <- ![B]; B <- ![A];")

    def test_syntax_error(self):
        with self.assertRaises(EvaluationError):
            translate("A <- #(1.0 2.0;")

    def test_empty_input(self):
        self.assertEqual(translate(""), {})


if __name__ == "__main__":
    unittest.main()
