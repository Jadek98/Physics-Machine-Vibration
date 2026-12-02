# Machine Vibration Simulator — Version 1.0

**Industrial Applications of Hooke's Law | Physics I final project**

This educational application converts the original Google Colab prototype into a Streamlit interface. It models undamped free vibration of an ideal linear spring–mass system released from rest at an initial displacement. Motor, pump and fan labels illustrate industrial applications; their actual geometry and loading are not modeled.

## Run the application

### Streamlit Community Cloud (recommended)

1. Extract the project ZIP. Upload the files inside it to the root of your GitHub repository (e.g. `machine-vibration-simulator`), alongside any existing `.gitignore`. Review the preserved notebook for private information or course-sharing restrictions before making the repository public.
2. Commit the files. The default branch is often `main`.
3. Sign into [Streamlit Community Cloud](https://share.streamlit.io/) with your GitHub account and authorize repository access.
4. Choose **Create app** / **New app**, and select your repository and branch. Set the main file path to `app.py`. Use Python 3.12 if choosing a runtime explicitly.
5. Deploy. Community Cloud installs the packages in `requirements.txt`. Verify the baseline below in the browser, then share the app URL with your instructor if permitted.

Official instructions: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

### Local installation (optional)

From the extracted project directory, using Python 3.11 or 3.12:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local address displayed in the terminal. Press Ctrl+C in the terminal to stop the server. VS Code is optional.

## Project files

| File | Purpose |
| --- | --- |
| `app.py` | Interactive sidebar, plots, reports, model notes and CSV exports |
| `calculations.py` | Reusable validation, physics, sampling, FFT and legacy calculation functions |
| `requirements.txt` | Python packages for deployment |
| `tests.py` | Automated numerical and regression checks |
| `machine_vibration_simulator_v1.0.ipynb` | Unmodified uploaded Colab notebook, preserved as a learning reference |
| `README.md` | Setup, methodology and verification notes |

## Using the simulator

The sidebar selects machine, measurement, units and input parameters. Results update automatically as inputs change. Tabs contain the waveform, energy plot, FFT spectrum, full report, data exports and model limitations. Inputs are SI values except rotational speed in RPM. The instantaneous measurement time does not change the sampling interval or plotted duration.

Baseline: Motor, Displacement, mm, 3600 RPM, 50 kg, 25000 N/m, 0.002 m amplitude, 0.1 s instantaneous time.

Expected: 1X = 60 Hz; natural frequency = 3.5588127 Hz; critical speed = 213.5287630 RPM (approximately); maximum spring-force magnitude = 50 N; total energy = 0.05 J; dominant FFT frequency = 3.4965035 Hz; energy status = Conserved; 1X status = Above Natural Frequency.

## Scientific methodology

- Angular natural frequency: `omega = sqrt(k/m)`; natural frequency: `f_n = omega/(2*pi)`.
- Free response: `x = A*cos(omega*t)`, `v = -A*omega*sin(omega*t)`, `a = -A*omega**2*cos(omega*t)`.
- Restoring force is `-k*x`; maximum force magnitude is `k*A`.
- Elastic potential energy is `0.5*k*x**2`; kinetic energy is `0.5*m*v**2`. Ideal total energy is `0.5*k*A**2`.
- Rotational frequencies are `RPM/60` and integer harmonics 2X–4X. The 1X screening band is a ratio of 0.90–1.10 relative to natural frequency. It is not an industry acceptance limit.
- Sampling matches the original notebook: `np.linspace(0, 2, 1001)`, 0.002 s interval, 500 Hz sampling rate, 250 Hz Nyquist frequency and 500/1001 Hz FFT bin spacing. Reject natural frequencies at or above Nyquist.
- The one-sided, unwindowed real FFT uses `abs(rfft)/N`, doubles positive-frequency amplitudes except the Nyquist bin when N is even, and excludes DC when identifying the dominant bin. Zero amplitude has no dominant frequency.
- Sampled extrema and RMS are computed over the fixed record. They may differ from theoretical full-cycle metrics. Finite duration, spectral leakage and low cycle counts limit FFT accuracy.

The model is not validated against actual equipment. It does not simulate forced vibration, damping, fault signatures, structural fatigue, failure progression or real machine operating safety. All exports are computational outputs, not measured industrial data.

## Experiment exports

Use **Export data** for each trial. Save files under unique trial identifiers so earlier results are not overwritten.

- `simulation_summary.csv`: one row with inputs, measurement type and unit, calculated scalar metrics, FFT and resonance assessments, model version, and data origin. Quantities use SI except RPM and the selected measurement units; `frequency_*` fields use Hz, `angular_frequency` rad/s, `critical_speed` RPM, energy fields J, `spring_force` N, sampling interval and time s. Blank dominant frequency or difference indicates no resolved peak.
- `waveform_energy.csv`: 1,001 rows, with time, SI displacement/velocity/acceleration, selected display measurement and energy components.
- `fft_spectrum.csv`: 501 one-sided frequency bins, amplitude and selected measurement/unit.

For the paper, vary one input at a time, record the exact inputs, compare the resulting values against independent theoretical calculations, and distinguish simulated predictions from measured data. A decline in hypothetical stiffness may illustrate changing resonance proximity but does not predict a failure time or prove a real machine is failing.

## Verification

Run `python -m unittest -v tests` from the project directory after installing requirements. Nine test groups cover all ten measurement-unit combinations against the original notebook, baseline equations, resonance, parameter scaling, zero amplitude, graph limits, aliasing, invalid input and machine-label invariance.

The conversion was tested numerically and the Python files compiled. The Streamlit package could not be installed in the conversion environment, so the actual browser interface and Community Cloud deployment still need verification. After deployment, verify the baseline, switch measurement types, test amplitude zero, test stiffness 2,000,000 N/m (graph limit about 63.662 Hz), test stiffness 200,000,000 N/m (Nyquist error), and download each CSV.

## Conversion notes

The supplied notebook is unchanged, and the legacy displacement calculations are retained in `calculations.py`. The app uses live widget updates instead of a Run button and tabs instead of one long report. Additional numerical-range validation and a warning for fewer than two recorded vibration cycles were added; the underlying physics is unchanged.
