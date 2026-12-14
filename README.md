# LMNT tungsten TDS demo

Demo of a FESTIM workflow to answer three questions about a tungsten sample
irradiated by the LMNT proton beam:

1. How much helium is generated in the sample?
2. How can it be removed, to measure it and confirm that amount?
3. What does that look like on a TDS?

## Run

```bash
conda env create -f environment.yml
conda activate lmnt-modelling

python 00_download_tendl.py                   # TENDL-2025 ENDF files for p + W
python 01_irradiation_conditions.py           # beam + TENDL -> gas production
python 02_festim_model.py helium_stabilises   # irradiation, rest and TDS (~5 min)
python 02_festim_model.py no_stabilisation    # same, second scenario
python 03_plot_irradiation.py                 # gas and trap build-up
python 04_plot_tds.py                         # TDS and helium release
python 05_make_gifs.py helium_stabilises      # gifs of the concentration profiles
```

All inputs are in `parameters.py`. Outputs go to `results/`, TENDL files to
`data/tendl/`. The plots share one style, `lmnt.mplstyle`.

A description of the model, its assumptions and the results is in
[report/report.pdf](report/report.pdf) (LaTeX source in `report/report.tex`),
and the highlights are in the slides `slides/LMNT_helium_TDS.pptx` (built by
`slides/make_slides.py`).

## Two scenarios

All the traps anneal near 2000 K. What is less certain is what a helium atom
does to the vacancy it sits in, so the model is run twice:

| Scenario | A vacancy that holds a helium atom |
|---|---|
| `helium_stabilises` | does not anneal: it stays until the helium has detrapped |
| `no_stabilisation` | anneals like an empty vacancy, and sets its helium free |

## Model

- 1D, 100 micron tungsten sample, both surfaces in vacuum (zero concentration).
- Four phases in one simulation: irradiation at 300 K, rest, TDS ramp, hold at
  the maximum temperature.
- Five gases: H, D, T, He3 and He4.
- The only gas source is transmutation in the tungsten: no implantation of
  the beam (it passes through the sample) and no uptake from the surfaces.
- Production rate = proton flux x TENDL-2025 production cross section.
- Fraction held in the sample: from the TENDL emission spectra and the range
  of each particle in tungsten (Bethe formula), assuming isotropic emission.
- H, D and T share the five damage-induced traps of Dark et al. 2024
  (Nucl. Fusion 64, 086026), with the trap creation and annealing model of
  that paper. The intrinsic trap of the paper is left out (defect-free single
  crystal).
- A high-temperature annealing term is added to every trap, so that they are
  gone at about 2000 K, following Zibrov et al. 2020 (Nucl. Mater. Energy).
  Its values are an assumption, not a fit.
- He3 and He4 are mobile, with a single trap of their own: the mono-vacancy
  (4.7 eV, DFT of Nguyen-Manh & Dudarev 2014, experiment 4.6 eV). They do not
  go in the hydrogen traps. No clustering.
- The empty vacancies are a species of the FESTIM model, created by the
  damage and removed by annealing reactions. Whether the vacancies that hold
  helium also anneal is the difference between the two scenarios.
- Trapped species use discontinuous (DG) elements, on a mesh refined down to
  1 nm at the surfaces.

## Results of the demo

At 0.1 dpa, 0.66 appm of He4 is produced and 0.41 appm stays in the sample
(with 1.9 appm of H, 0.39 of D, 0.10 of T and 0.015 of He3).

| | `helium_stabilises` | `no_stabilisation` |
|---|---|---|
| H, D, T: peak, 99 % released | 1232 K, 1338 K | 1232 K, 1338 K |
| He: peak, 99 % released | 2176 K, 2204 K | 2166 K, 2186 K |

The two scenarios differ by 10 to 20 K. The helium is held back by the
empty vacancies, which re-trap it, and comes out when they have annealed.
Published helium TDS on implanted tungsten needed a hold at about 2500 K, so
a hold is worth planning even though the model does not need it.

![TDS](results/tds.png)

![Helium release](results/helium_release.png)

![He4 profiles](results/He4_helium_stabilises.gif)

## Known simplifications

- Values marked `PLACEHOLDER` or `ASSUMPTION` in `parameters.py` are rough
  numbers: damage rate, He diffusivity, He trap density and annealing,
  high-temperature annealing.
- Helium release is limited by re-trapping, so it follows the density of
  empty vacancies near 2000 K, which is set by the assumed high-temperature
  annealing. In a side run (not in this repository), 10 appm of defects that
  never anneal moved the helium peak from 2180 to 2390 K.
- No helium clustering or bubbles: if vacancies cluster around the helium
  during the ramp, release moves to higher temperature.
- Uniform damage and gas production through the sample. Gas atoms that stop
  in the sample are assumed to stop where they were born.
- The emission of the particles is assumed isotropic, and the Bethe formula
  overestimates the stopping power by a few percent.
