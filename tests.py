"""Run with python -m unittest -v tests. Compare to the original notebook as well as independent equations."""
import contextlib
import io
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from calculations import simulate, MACHINES, UNITS

NOTEBOOK = Path(__file__).with_name("machine_vibration_simulator_v1.0.ipynb")


def notebook_run(**changes):
    defaults = dict(machine_type="Motor", measurement_type="Displacement", unit_type="mm", rpm=3600,
                    mass=50, stiffness=25000, amplitude=.002, time=.1)
    defaults.update(changes)
    d = defaults
    values = [MACHINES.index(d["machine_type"]) + 1, tuple(UNITS).index(d["measurement_type"]) + 1,
              tuple(UNITS[d["measurement_type"]]).index(d["unit_type"]) + 1,
              *[d[k] for k in ("rpm", "mass", "stiffness", "amplitude", "time")]]
    src = ''.join(json.loads(NOTEBOOK.read_text())["cells"][0]["source"])
    env = {}
    with patch("builtins.input", side_effect=map(str, values)), contextlib.redirect_stdout(io.StringIO()):
        exec(compile(src, str(NOTEBOOK), "exec"), env)
    return env


class SimulatorTests(unittest.TestCase):
    def test_all_measurements_and_units_match_notebook(self):
        for measurement, units in UNITS.items():
            for unit in units:
                with self.subTest(measurement=measurement, unit=unit):
                    args = dict(measurement_type=measurement, unit_type=unit)
                    actual, expected = simulate(**args), notebook_run(**args)
                    for key in actual.keys() & expected.keys():
                        if isinstance(actual[key], (np.ndarray, float, int, np.number)):
                            np.testing.assert_allclose(actual[key], expected[key], rtol=1e-12, atol=1e-12, err_msg=key)
                        else:
                            self.assertEqual(actual[key], expected[key], key)

    def test_baseline_equations(self):
        r = simulate()
        self.assertAlmostEqual(r["natural_frequency"], math.sqrt(500)/(2*math.pi))
        self.assertAlmostEqual(r["spring_force"], 50)
        self.assertAlmostEqual(r["potential_energy"], .05)
        np.testing.assert_allclose(r["total_energy_array"], .05, atol=1e-12)
        self.assertEqual(r["energy_status"], "Conserved")
        self.assertEqual(r["sample_count"], 1001)
        self.assertAlmostEqual(r["sampling_frequency"], 500)
        self.assertAlmostEqual(r["nyquist_frequency"], 250)
        self.assertAlmostEqual(r["dominant_frequency"], 7*500/1001)
        self.assertLessEqual(r["fft_frequency_difference"], r["frequency_resolution"]/2)
        self.assertEqual([r[f"frequency_{i}x"] for i in range(1,5)], [60,120,180,240])

    def test_resonance(self):
        for rpm, status in [(100,"Below Natural Frequency"), (214,"Potential Resonance"), (3600,"Above Natural Frequency")]:
            self.assertEqual(simulate(rpm=rpm)["resonance_status"], status)
        np.testing.assert_array_equal(simulate(rpm=214)["converted_array"], simulate(rpm=3600)["converted_array"])

    def test_scaling(self):
        base = simulate()
        self.assertAlmostEqual(simulate(mass=100)["natural_frequency"], base["natural_frequency"]/math.sqrt(2))
        self.assertAlmostEqual(simulate(stiffness=50000)["natural_frequency"], base["natural_frequency"]*math.sqrt(2))
        self.assertAlmostEqual(simulate(amplitude=.004)["potential_energy"], .2)

    def test_zero_amplitude(self):
        for measurement, units in UNITS.items():
            r = simulate(amplitude=0, measurement_type=measurement, unit_type=next(iter(units)))
            self.assertIsNone(r["dominant_frequency"])
            self.assertIsNone(r["fft_frequency_difference"])
            self.assertEqual(r["fft_status"], "No Vibration Detected")
            self.assertEqual(r["dominant_amplitude"], 0)
            self.assertEqual(r["selected_rms"], 0)
            np.testing.assert_array_equal(r["total_energy_array"], 0)

    def test_graph_limit(self):
        self.assertEqual(simulate()["fft_display_limit"], 20)
        self.assertAlmostEqual(simulate(stiffness=2e6)["fft_display_limit"], 200/math.pi)
        self.assertEqual(simulate(stiffness=50e6)["fft_display_limit"], 250)

    def test_aliasing(self):
        self.assertGreater(simulate(stiffness=50e6)["natural_frequency"], 150)
        with self.assertRaisesRegex(ValueError, "Nyquist"):
            simulate(stiffness=2e8)

    def test_invalid_values(self):
        for inputs in [dict(machine_type="bad"), dict(measurement_type="bad"), dict(unit_type="g"), dict(rpm=-1),
                       dict(mass=0), dict(stiffness=0), dict(amplitude=-1), dict(time=-1), dict(mass="hello"),
                       dict(mass=float('nan')), dict(stiffness=float('inf')), dict(amplitude=1e200)]:
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                simulate(**inputs)

    def test_machine_labels_do_not_change_physics(self):
        for machine in MACHINES:
            np.testing.assert_array_equal(simulate(machine_type=machine)["converted_array"], simulate()["converted_array"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
