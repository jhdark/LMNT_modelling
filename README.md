# LMNT tungsten TDS demo

Demo of a FESTIM workflow to answer: after a tungsten sample is irradiated by
the LMNT proton beam, how hot does a TDS need to go to release all the
hydrogen isotopes and helium produced in it?

## Run

```bash
conda env create -f environment.yml
conda activate lmnt-modelling

python 00_download_tendl.py           # TENDL-2025 ENDF files for p + W
python 01_irradiation_conditions.py   # beam + TENDL -> gas production
python 02_festim_model.py             # irradiation, rest and TDS (~5 min)
python 03_plot_irradiation.py         # gas and trap build-up during irradiation
python 04_plot_tds.py                 # TDS spectra and release temperatures
python 05_make_gifs.py                # gifs of the concentration profiles
```

All inputs are in `parameters.py`. Outputs go to `results/`, TENDL files to
`data/tendl/`.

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
  gone at about 2000 K, following Zibrov et al. 2020 (J. Nucl. Mater. 531,
  152017). It is an assumption, not a fit.
- He3 and He4 are mobile, with a single trap of their own: the mono-vacancy
  (4.7 eV, DFT of Nguyen-Manh & Dudarev 2014, experiment 4.6 eV). They do not
  go in the hydrogen traps. No clustering.
- Only the empty vacancies anneal: a vacancy that holds a helium atom stays
  until the helium has left. The empty vacancies are therefore a species of
  the FESTIM model, not a trap density known in advance.
- Trapped species use discontinuous (DG) elements, on a mesh refined down to
  1 nm at the surfaces.

## Results of the demo

| | 99 % released |
|---|---|
| H, D, T | 1340 K, during the 1 K/s ramp |
| He, empty vacancies anneal near 2000 K (default) | 2200 K, during the ramp |
| He, `high_temperature_annealing` switched off | 14 minutes into the hold at 2500 K |

## Known simplifications

- Values marked `PLACEHOLDER` or `ASSUMPTION` in `parameters.py` are rough
  numbers: damage rate, He diffusivity, He trap density and annealing,
  high-temperature annealing.
- Helium release is limited by re-trapping, so it follows the density of
  empty vacancies at high temperature. That density is the least certain
  input of the model.
- No helium clustering or bubbles: if vacancies cluster around the helium
  during the ramp, release moves to higher temperature.
- Uniform damage and gas production through the sample. Gas atoms that stop
  in the sample are assumed to stop where they were born.
- The emission of the particles is assumed isotropic, and the Bethe formula
  overestimates the stopping power by a few percent.
