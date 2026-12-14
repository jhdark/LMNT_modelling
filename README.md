# LMNT tungsten TDS demo

Demo of a FESTIM workflow to answer: after a tungsten sample is irradiated by
the LMNT proton beam, how hot does a TDS need to go to release all the
hydrogen isotopes and helium produced in it?

## Run

```bash
conda env create -f environment.yml
conda activate lmnt-modelling

python 00_download_tendl.py                   # TENDL-2025 ENDF files for p + W
python 01_irradiation_conditions.py           # beam + TENDL -> gas production
python 02_festim_model.py traps_anneal        # irradiation, rest and TDS (~5 min)
python 02_festim_model.py traps_survive       # same, second scenario
python 03_plot_irradiation.py                 # gas and trap build-up
python 04_plot_tds.py                         # TDS of the two scenarios
python 05_make_gifs.py traps_anneal           # gifs of the concentration profiles
python 05_make_gifs.py traps_survive
```

All inputs are in `parameters.py`. Outputs go to `results/`, TENDL files to
`data/tendl/`. The plots share one style, `lmnt.mplstyle`.

A detailed description of the model, its assumptions and the results is in
[report/report.pdf](report/report.pdf) (LaTeX source in `report/report.tex`).

## Two scenarios

The release of helium depends on what happens to the traps above 1300 K,
which the trap model was not fitted for. The model is therefore run twice:

| Scenario | Annealing of the traps |
|---|---|
| `traps_anneal` | Dark et al. 2024, plus a term that removes all traps near 2000 K |
| `traps_survive` | Dark et al. 2024 only: 70 to 130 appm of each trap left at 2500 K |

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
- In the `traps_anneal` scenario a high-temperature annealing term is added
  to every trap, so that they are gone at about 2000 K, following Zibrov et
  al. 2020 (Nucl. Mater. Energy). It is an assumption, not a fit.
- He3 and He4 are mobile, with a single trap of their own: the mono-vacancy
  (4.7 eV, DFT of Nguyen-Manh & Dudarev 2014, experiment 4.6 eV). They do not
  go in the hydrogen traps. No clustering.
- Only the empty vacancies anneal: a vacancy that holds a helium atom stays
  until the helium has left. The empty vacancies are therefore a species of
  the FESTIM model, not a trap density known in advance.
- Trapped species use discontinuous (DG) elements, on a mesh refined down to
  1 nm at the surfaces.

## Results of the demo

| 99 % released | `traps_anneal` | `traps_survive` |
|---|---|---|
| H, D, T | 1340 K, during the 1 K/s ramp | 1340 K, during the ramp |
| He | 2200 K, during the ramp | 14 minutes into the hold at 2500 K (31 % out when the ramp ends) |

![TDS of the two scenarios](results/tds.png)

![Helium release](results/helium_release.png)

![He4 profiles](results/He4_traps_anneal.gif)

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
