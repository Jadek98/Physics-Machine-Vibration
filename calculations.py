"""Reusable physics functions from the Version 1.0 Colab notebook.

All physical calculations use SI units internally. No Streamlit dependency.
"""
import math
import numpy as np

MACHINES = ("Motor", "Pump", "Fan")
UNITS = {
    "Displacement": {"m": 1.0, "mm": 1000.0, "µm": 1e6, "mil": 1 / 0.0000254},
    "Velocity": {"m/s": 1.0, "mm/s": 1000.0, "in/s": 1 / 0.0254},
    "Acceleration": {"m/s²": 1.0, "g": 1 / 9.80665, "ft/s²": 1 / 0.3048},
}


def validate_inputs(machine_type, measurement_type, unit_type, rpm, mass, stiffness, amplitude, time):
    if machine_type not in MACHINES:
        raise ValueError("Invalid machine selection.")
    if measurement_type not in UNITS:
        raise ValueError("Invalid measurement selection.")
    if unit_type not in UNITS[measurement_type]:
        raise ValueError("Invalid unit selection for this measurement.")
    try:
        rpm, mass, stiffness, amplitude, time = map(float, (rpm, mass, stiffness, amplitude, time))
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError("Machine properties must be numerical values.") from exc
    if not all(math.isfinite(v) for v in (rpm, mass, stiffness, amplitude, time)):
        raise ValueError("All machine properties must be finite numbers.")
    if rpm < 0:
        raise ValueError("RPM cannot be negative.")
    if mass <= 0:
        raise ValueError("Mass must be greater than zero.")
    if stiffness <= 0:
        raise ValueError("Stiffness must be greater than zero.")
    if amplitude < 0:
        raise ValueError("Amplitude cannot be negative.")
    if time < 0:
        raise ValueError("Time cannot be negative.")
    return rpm, mass, stiffness, amplitude, time


def calculate_sampling():
    time_array = np.linspace(0, 2, 1001)  # Preserve original notebook sampling.
    sample_count = len(time_array)
    sampling_interval = time_array[1] - time_array[0]
    sampling_frequency = 1 / sampling_interval
    return dict(time_array=time_array, sample_count=sample_count,
                sampling_interval=sampling_interval, sampling_frequency=sampling_frequency,
                nyquist_frequency=sampling_frequency / 2,
                frequency_resolution=sampling_frequency / sample_count)


def calculate_rotational_frequencies(rpm):
    frequency_1x = rpm / 60
    return {f"frequency_{i}x": frequency_1x * i for i in range(1, 5)}


def calculate_mechanical_properties(mass, stiffness, amplitude, nyquist_frequency):
    angular_frequency = math.sqrt(stiffness / mass)
    natural_frequency = angular_frequency / (2 * math.pi)
    if natural_frequency >= nyquist_frequency:
        raise ValueError("Natural frequency reaches or exceeds the Nyquist frequency. A higher sampling frequency is required.")
    if not math.isfinite(natural_frequency) or natural_frequency <= 0:
        raise ValueError("Natural frequency is outside the numerical range of the simulator.")
    return dict(angular_frequency=angular_frequency, natural_frequency=natural_frequency,
                spring_force=stiffness * amplitude,
                potential_energy=stiffness * amplitude ** 2 / 2)


def calculate_resonance(frequency_1x, natural_frequency):
    frequency_ratio = frequency_1x / natural_frequency
    if 0.90 <= frequency_ratio <= 1.10:
        resonance_status = "Potential Resonance"
    elif frequency_ratio < 0.90:
        resonance_status = "Below Natural Frequency"
    else:
        resonance_status = "Above Natural Frequency"
    return dict(critical_speed=natural_frequency * 60,
                frequency_difference=abs(frequency_1x - natural_frequency),
                frequency_ratio=frequency_ratio, resonance_status=resonance_status)


def generate_waveforms(amplitude, angular_frequency, time_array):
    return dict(displacement_array=amplitude * np.cos(angular_frequency * time_array),
                velocity_array=-amplitude * angular_frequency * np.sin(angular_frequency * time_array),
                acceleration_array=-angular_frequency ** 2 * amplitude * np.cos(angular_frequency * time_array))


def calculate_energy(mass, stiffness, displacement_array, velocity_array):
    potential_energy_array = 0.5 * stiffness * displacement_array ** 2
    kinetic_energy_array = 0.5 * mass * velocity_array ** 2
    total_energy_array = potential_energy_array + kinetic_energy_array
    maximum_total_energy = np.max(total_energy_array)
    minimum_total_energy = np.min(total_energy_array)
    return dict(potential_energy_array=potential_energy_array, kinetic_energy_array=kinetic_energy_array,
                total_energy_array=total_energy_array,
                maximum_potential_energy=np.max(potential_energy_array),
                maximum_kinetic_energy=np.max(kinetic_energy_array),
                maximum_total_energy=maximum_total_energy, minimum_total_energy=minimum_total_energy,
                energy_difference=maximum_total_energy - minimum_total_energy,
                energy_status="Conserved" if np.isclose(maximum_total_energy, minimum_total_energy,
                                                        rtol=1e-9, atol=1e-12) else "Not Conserved")


def calculate_measurements(measurement_type, unit_type, waveforms, amplitude, angular_frequency, time):
    conversion_factor = UNITS[measurement_type][unit_type]
    selected_array = waveforms[measurement_type.lower() + "_array"]
    converted_array = selected_array * conversion_factor
    if measurement_type == "Displacement":
        selected_instantaneous = amplitude * math.cos(angular_frequency * time)
    elif measurement_type == "Velocity":
        selected_instantaneous = -amplitude * angular_frequency * math.sin(angular_frequency * time)
    else:
        selected_instantaneous = -angular_frequency ** 2 * amplitude * math.cos(angular_frequency * time)
    selected_max = np.max(converted_array)
    selected_min = np.min(converted_array)
    return dict(conversion_factor=conversion_factor, selected_array=selected_array, converted_array=converted_array,
                selected_max=selected_max, selected_min=selected_min,
                selected_peak=np.max(np.abs(converted_array)), selected_peak_to_peak=selected_max - selected_min,
                selected_rms=np.sqrt(np.mean(converted_array ** 2)), selected_instantaneous=selected_instantaneous,
                converted_instantaneous=selected_instantaneous * conversion_factor)


def calculate_fft(converted_array, sample_count, sampling_interval, natural_frequency, amplitude):
    fft_values = np.fft.rfft(converted_array)
    fft_frequencies = np.fft.rfftfreq(sample_count, d=sampling_interval)
    fft_amplitudes = np.abs(fft_values) / sample_count
    fft_amplitudes[1:] *= 2
    if sample_count % 2 == 0:
        fft_amplitudes[-1] /= 2
    if amplitude == 0 or not np.any(fft_amplitudes[1:] > 0):
        dominant_index, dominant_frequency, dominant_amplitude = None, None, 0.0
        fft_frequency_difference = None
        fft_status = "No Vibration Detected" if amplitude == 0 else "No Nonzero-Frequency Peak Resolved"
    else:
        dominant_index = np.argmax(fft_amplitudes[1:]) + 1
        dominant_frequency = fft_frequencies[dominant_index]
        dominant_amplitude = fft_amplitudes[dominant_index]
        fft_frequency_difference = abs(dominant_frequency - natural_frequency)
        fft_status = "Vibration Detected"
    return dict(fft_values=fft_values, fft_frequencies=fft_frequencies, fft_amplitudes=fft_amplitudes,
                dominant_index=dominant_index, dominant_frequency=dominant_frequency,
                dominant_amplitude=dominant_amplitude, fft_frequency_difference=fft_frequency_difference,
                fft_status=fft_status)


def legacy_displacement_calculations(displacement_array, amplitude, angular_frequency, time):
    """Original Lesson calculations retained as an active learning reference."""
    displacement = amplitude * math.cos(angular_frequency * time)
    peak_displacement = np.max(np.abs(displacement_array))
    peak_to_peak_displacement = np.max(displacement_array) - np.min(displacement_array)
    squared_displacement = displacement_array ** 2
    mean_squared_displacement = np.mean(squared_displacement)
    rms_displacement = np.sqrt(mean_squared_displacement)
    return dict(displacement=displacement, peak_displacement=peak_displacement,
                peak_to_peak_displacement=peak_to_peak_displacement, squared_displacement=squared_displacement,
                mean_squared_displacement=mean_squared_displacement, rms_displacement=rms_displacement,
                peak_displacement_mm=peak_displacement * 1000,
                peak_displacement_um=peak_displacement * 1000000,
                peak_displacement_in=peak_displacement / 0.0254,
                peak_displacement_mil=peak_displacement / 0.0000254)


def simulate(machine_type="Motor", measurement_type="Displacement", unit_type="mm", rpm=3600,
             mass=50, stiffness=25000, amplitude=0.002, time=0.1):
    """Run one deterministic trial; return inputs, scalar results and all arrays."""
    rpm, mass, stiffness, amplitude, time = validate_inputs(machine_type, measurement_type, unit_type,
                                                             rpm, mass, stiffness, amplitude, time)
    result = dict(machine_type=machine_type, measurement_type=measurement_type, unit_type=unit_type,
                  rpm=rpm, mass=mass, stiffness=stiffness, amplitude=amplitude, time=time)
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            result.update(calculate_sampling())
            result.update(calculate_rotational_frequencies(rpm))
            result.update(calculate_mechanical_properties(mass, stiffness, amplitude, result["nyquist_frequency"]))
            w, fn = result["angular_frequency"], result["natural_frequency"]
            result.update(calculate_resonance(result["frequency_1x"], fn))
            waveforms = generate_waveforms(amplitude, w, result["time_array"])
            result.update(waveforms)
            result.update(calculate_energy(mass, stiffness, waveforms["displacement_array"], waveforms["velocity_array"]))
            result.update(calculate_measurements(measurement_type, unit_type, waveforms, amplitude, w, time))
            result.update(calculate_fft(result["converted_array"], result["sample_count"], result["sampling_interval"], fn, amplitude))
            result.update(legacy_displacement_calculations(waveforms["displacement_array"], amplitude, w, time))
            result["fft_display_limit"] = min(max(20, fn * 2), result["nyquist_frequency"])
            if not all(np.all(np.isfinite(v)) for v in result.values() if isinstance(v, (int, float, np.number, np.ndarray))):
                raise ValueError("Calculated results exceed the numerical range of the simulator.")
    except (OverflowError, FloatingPointError) as exc:
        raise ValueError("Calculated results exceed the numerical range of the simulator. Use less extreme inputs.") from exc
    return result
