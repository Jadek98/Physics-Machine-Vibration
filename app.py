"""Streamlit user interface for the Machine Vibration Simulator."""
import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
from calculations import MACHINES, UNITS, simulate

st.set_page_config(page_title="Machine Vibration Simulator", page_icon="⚙️", layout="wide")


def plot_results(r, kind):
    """Generate a separate Matplotlib figure for each analysis."""
    fig, ax = plt.subplots(figsize=(10, 3.8), layout="constrained")
    machine, measurement, unit = r["machine_type"], r["measurement_type"], r["unit_type"]
    if kind == "waveform":
        ax.plot(r["time_array"], r["converted_array"], color="#23659b", lw=1.5)
        ax.set(xlabel="Time (s)", ylabel=f"{measurement} ({unit})", title=f"{machine} {measurement} Waveform")
    elif kind == "energy":
        ax.plot(r["time_array"], r["potential_energy_array"], label="Potential energy", color="#23659b")
        ax.plot(r["time_array"], r["kinetic_energy_array"], label="Kinetic energy", color="#c47624")
        ax.plot(r["time_array"], r["total_energy_array"], label="Total mechanical energy", color="#26805a", ls="--")
        ax.set(xlabel="Time (s)", ylabel="Energy (J)", title=f"{machine} Mechanical Energy Analysis")
        ax.legend(loc="best")
    else:
        ax.plot(r["fft_frequencies"], r["fft_amplitudes"], label="FFT spectrum", color="#23659b")
        if r["dominant_frequency"] is not None:
            ax.axvline(r["dominant_frequency"], color="#bb3030", ls="--", label="Dominant frequency")
        ax.axvline(r["natural_frequency"], color="#26805a", ls="--", label="Theoretical natural frequency")
        ax.set(xlabel="Frequency (Hz)", ylabel=f"Peak {measurement.lower()} ({unit})",
               title=f"{machine} {measurement} Frequency Spectrum", xlim=(0, r["fft_display_limit"]))
        ax.legend(loc="best")
    ax.grid(True, alpha=0.23)
    st.pyplot(fig)
    plt.close(fig)


def display_value(value, decimals=7):
    if value is None:
        return "N/A"
    if isinstance(value, str):
        return value
    if value != 0 and (abs(value) < 10 ** -decimals or abs(value) >= 1e9):
        return f"{value:.6e}"
    return f"{value:,.{decimals}f}"


def report_table(r, fields):
    rows = [{"Quantity": label, "Value": display_value(r[key], places), "Unit": unit if r[key] is not None else ""}
            for label, key, unit, places in fields]
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


def report_sections(r):
    u = r["unit_type"]
    return {
        "Machine configuration": [("Machine type", "machine_type", "", 0), ("Measurement type", "measurement_type", "", 0),
            ("Display unit", "unit_type", "", 0), ("Rotational speed", "rpm", "RPM", 2), ("Mass", "mass", "kg", 4),
            ("Stiffness", "stiffness", "N/m", 4), ("Displacement amplitude", "amplitude", "m", 7), ("Selected time", "time", "s", 4)],
        "Rotational frequency analysis": [(f"{i}X rotational frequency", f"frequency_{i}x", "Hz", 4) for i in range(1, 5)],
        "Mechanical analysis": [("Angular natural frequency", "angular_frequency", "rad/s", 4),
            ("Natural frequency", "natural_frequency", "Hz", 7), ("Maximum spring force (magnitude)", "spring_force", "N", 7),
            ("Maximum elastic potential energy", "potential_energy", "J", 7)],
        "Resonance screening (1X)": [("Natural frequency", "natural_frequency", "Hz", 7), ("Operating frequency", "frequency_1x", "Hz", 4),
            ("Critical speed", "critical_speed", "RPM", 4), ("Absolute frequency difference", "frequency_difference", "Hz", 7),
            ("Frequency ratio", "frequency_ratio", "", 7), ("Assessment", "resonance_status", "", 0)],
        "Mechanical energy analysis": [("Sampled maximum potential energy", "maximum_potential_energy", "J", 7),
            ("Sampled maximum kinetic energy", "maximum_kinetic_energy", "J", 7), ("Maximum total energy", "maximum_total_energy", "J", 7),
            ("Minimum total energy", "minimum_total_energy", "J", 7), ("Total energy variation", "energy_difference", "J", 7),
            ("Energy conservation", "energy_status", "", 0)],
        f"{r['measurement_type']} analysis": [("Instantaneous measurement", "converted_instantaneous", u, 7),
            ("Sampled maximum", "selected_max", u, 7), ("Sampled minimum", "selected_min", u, 7), ("Sampled peak", "selected_peak", u, 7),
            ("Sampled peak-to-peak", "selected_peak_to_peak", u, 7), ("Sampled RMS", "selected_rms", u, 7)],
        "Frequency spectrum analysis": [("Sample count", "sample_count", "", 0), ("Sampling interval", "sampling_interval", "s", 7),
            ("Sampling frequency", "sampling_frequency", "Hz", 4), ("Nyquist frequency", "nyquist_frequency", "Hz", 4),
            ("Frequency resolution", "frequency_resolution", "Hz", 7), ("FFT status", "fft_status", "", 0),
            ("Dominant frequency", "dominant_frequency", "Hz", 7), ("Dominant amplitude", "dominant_amplitude", u, 7),
            ("Theoretical natural frequency", "natural_frequency", "Hz", 7), ("FFT frequency difference", "fft_frequency_difference", "Hz", 7),
            ("FFT graph limit", "fft_display_limit", "Hz", 7)],
    }


def downloads(r, sections):
    """Full-precision CSVs; inputs are included in the one-row trial summary."""
    keys = dict((key, unit) for fields in sections.values() for _, key, unit, _ in fields)
    summary = {key: r[key] for key in keys}
    summary.update(model_version="1.0", data_origin="computational simulation", duration_s=2.0,
                   resonance_screening_tolerance=0.10)
    summary_csv = pd.DataFrame([summary]).to_csv(index=False)
    waveform = pd.DataFrame({"time_s": r["time_array"], "displacement_m": r["displacement_array"],
        "velocity_m_per_s": r["velocity_array"], "acceleration_m_per_s2": r["acceleration_array"],
        "selected_measurement": r["converted_array"], "selected_unit": r["unit_type"],
        "potential_energy_J": r["potential_energy_array"], "kinetic_energy_J": r["kinetic_energy_array"],
        "total_energy_J": r["total_energy_array"]})
    spectrum = pd.DataFrame({"frequency_Hz": r["fft_frequencies"], "peak_amplitude": r["fft_amplitudes"],
                             "measurement_type": r["measurement_type"], "unit": r["unit_type"]})
    st.caption("Save the one-row summary for each experimental trial. Waveform and spectrum exports contain the underlying sampled data, not measured machine readings.")
    cols = st.columns(3)
    for col, label, data, filename in zip(cols,
        ["Download trial summary", "Download waveform + energy", "Download FFT spectrum"],
        [summary_csv, waveform.to_csv(index=False), spectrum.to_csv(index=False)],
        ["simulation_summary.csv", "waveform_energy.csv", "fft_spectrum.csv"]):
        col.download_button(label, data.encode("utf-8-sig"), filename, "text/csv", use_container_width=True)


st.title("Machine Vibration Simulator")
st.caption("Industrial Applications of Hooke's Law  •  Version 1.0  •  Physics I Final Project")
st.markdown("Explore an ideal spring–mass system, compare operating and natural frequencies, and export computational experiment data.")
with st.sidebar:
    st.header("Machine configuration")
    machine = st.selectbox("Machine type", MACHINES)
    measurement = st.selectbox("Measurement type", tuple(UNITS))
    unit = st.selectbox("Display unit", tuple(UNITS[measurement]), index=1, key=f"unit_{measurement}")
    rpm = st.number_input("Operating speed (RPM)", value=3600.0, step=100.0)
    mass = st.number_input("Mass (kg)", value=50.0, step=5.0, format="%.6f")
    stiffness = st.number_input("Stiffness (N/m)", value=25000.0, step=5000.0, format="%.6f")
    amplitude = st.number_input("Initial displacement amplitude (m)", value=0.002, step=0.001, format="%.9f")
    time = st.number_input("Instantaneous measurement time (s)", value=0.1, step=0.1, format="%.6f")
    st.caption("Results update automatically when you change an input. The plotted record is always 0–2 s (1,001 samples at 500 Hz). The selected time only controls the instantaneous measurement.")
    st.divider()
    st.caption("Educational model — not a machine condition or safety certification tool.")
try:
    r = simulate(machine, measurement, unit, rpm, mass, stiffness, amplitude, time)
except ValueError as exc:
    st.error(str(exc))
    st.info("Correct the input in the sidebar to continue. No invalid simulation results are displayed.")
    st.stop()

cols = st.columns(4)
for col, label, key, suffix in zip(cols, ["Natural frequency", "Operating frequency (1X)", "Critical speed (1X)", "Total mechanical energy"],
        ["natural_frequency", "frequency_1x", "critical_speed", "potential_energy"], ["Hz", "Hz", "RPM", "J"]):
    col.metric(label, f"{display_value(r[key], 4)} {suffix}")
if r["resonance_status"] == "Potential Resonance":
    st.warning("Potential resonance: operating 1X frequency is within ±10% of the theoretical natural frequency. Forced response is not modeled.")
else:
    st.info(f"1X screening: {r['resonance_status']}. This does not establish equipment safety or rule out other excitation frequencies.")
if r["natural_frequency"] * r["time_array"][-1] < 2:
    st.warning("Fewer than two cycles fit in the 2-second record. The dominant FFT bin and sampled amplitude statistics may poorly represent the theoretical oscillation.")
if r["dominant_frequency"] is None:
    st.info(r["fft_status"] + ". No dominant frequency or frequency difference is reported.")

wave_tab, energy_tab, fft_tab, report_tab, export_tab, model_tab = st.tabs(
    ["Waveform", "Energy", "FFT spectrum", "Full report", "Export data", "Model & limitations"])
sections = report_sections(r)
with wave_tab:
    st.subheader(f"{measurement} waveform")
    plot_results(r, "waveform")
    report_table(r, sections[f"{measurement} analysis"])
    st.caption("Peak, peak-to-peak and RMS are computed from the sampled 2-second record.")
with energy_tab:
    st.subheader("Mechanical energy conservation")
    plot_results(r, "energy")
    report_table(r, sections["Mechanical energy analysis"])
    st.caption("The ideal model exchanges elastic potential and kinetic energy without dissipation.")
with fft_tab:
    st.subheader("Frequency spectrum")
    plot_results(r, "fft")
    report_table(r, sections["Frequency spectrum analysis"])
    st.caption("One-sided, unwindowed FFT peak amplitudes. Finite record length and spectral leakage can shift the apparent peak and reduce its amplitude. RPM harmonics are calculated separately; they are not injected into the waveform.")
with report_tab:
    st.subheader("Simulation report")
    for section, fields in sections.items():
        st.markdown(f"**{section}**")
        report_table(r, fields)
with export_tab:
    st.subheader("Experimental data exports")
    downloads(r, sections)
with model_tab:
    st.subheader("Model information")
    st.markdown("""
- Single-degree-of-freedom spring–mass system; undamped free vibration released from rest at the initial displacement.
- Principles: Hooke's law, Newton's second law, and conservation of mechanical energy.
- Frequency analysis: one-sided Fast Fourier Transform (FFT).
- Application: illustrative industrial mechanical vibration analysis.
""")
    st.latex(r"F=-kx,\qquad \omega_n=\sqrt{k/m},\qquad f_n=\frac{\omega_n}{2\pi}")
    st.latex(r"x(t)=A\cos(\omega_n t),\quad v(t)=-A\omega_n\sin(\omega_n t),\quad a(t)=-A\omega_n^2\cos(\omega_n t)")
    st.latex(r"E=\frac12kx^2+\frac12mv^2=\frac12kA^2")
    st.subheader("Scientific limitations")
    st.markdown("""
1. Linear stiffness and constant mass; no damping or friction.
2. No external excitation forces or forced resonance amplification.
3. Resonance screening is an educational ±10% threshold for 1X only, not an engineering acceptance limit.
4. FFT accuracy is limited by sampling, frequency-bin spacing and spectral leakage. Frequencies at or above Nyquist are rejected.
5. Machine type and RPM do not alter the free-vibration waveform.
6. Sampled extrema and RMS may differ from theoretical full-cycle values.
7. Not intended for actual equipment fault diagnosis, fatigue-life prediction or operating safety decisions.
8. Outputs are simulated, not measured industrial data.
""")
    st.caption("Original Colab notebook and legacy displacement calculations are preserved in the source repository.")
