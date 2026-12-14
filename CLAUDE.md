# CLAUDE.md

Context for an AI assistant (Claude, Codex or other) working in this repository.

## What this is

A demo of a FESTIM workflow for one question: after a tungsten sample is
irradiated by the 30 MeV proton cyclotron of the LMNT facility (MIT PSFC), how
hot does a thermal desorption (TDS) system need to go to release all the
hydrogen isotopes and helium produced in the sample?

It is a demonstration of the method, not a design calculation. Several inputs
are placeholders (see below), so read the results as indicative.

## Layout

The scripts run in order, each one a single story read top to bottom. All the
inputs are in `parameters.py`; each step saves its outputs in `results/` for
the next one.

| File | What it does |
|---|---|
| `parameters.py` | Every input: beam, sample, TDS, diffusion, traps |
| `00_download_tendl.py` | Downloads the TENDL-2025 ENDF files for p + W to `data/tendl/` |
| `01_irradiation_conditions.py` | Proton flux, irradiation time, gas production and the fraction that stops in the sample |
| `02_festim_model.py` | The FESTIM simulation of one scenario: irradiation, rest, TDS ramp, TDS hold (about 5 minutes) |
| `03_plot_irradiation.py` | Gas and trap build-up during the irradiation |
| `04_plot_tds.py` | TDS spectra, trap annealing, helium release in the two scenarios, and when 99 % of each gas is released |
| `05_make_gifs.py` | GIFs of the concentration profiles of one scenario |
| `lmnt.mplstyle` | Matplotlib style shared by all the plots |
| `report/report.tex` | Informal report for the team: model, assumptions, results (compiled to `report/report.pdf`) |
| `slides/make_slides.py` | Builds the slide deck `slides/LMNT_helium_TDS.pptx` (needs `python-pptx`) |

## Running

```bash
conda env create -f environment.yml
conda activate lmnt-modelling
python 00_download_tendl.py
python 01_irradiation_conditions.py
python 02_festim_model.py helium_stabilises
python 02_festim_model.py no_stabilisation
python 03_plot_irradiation.py
python 04_plot_tds.py
python 05_make_gifs.py helium_stabilises
```

All the traps are taken to anneal near 2000 K. What is less certain is
whether a helium atom stabilises the vacancy it sits in. Two scenarios are
defined in `parameters.py` (`helium_stabilises`, the default, and
`no_stabilisation`) and the helium results are given for both. Never quote a
helium release temperature without naming its scenario.

There are no tests. To check a change, rerun the chain and look at:

- the gas inventory at the end of the irradiation, which should match
  `retained_concentration x thickness` from step 1 to better than 0.1 %;
- the desorption flux, which should match the rate of inventory loss;
- the trapped profiles next to the surfaces, which should be smooth.

## Code style

The owner values clarity over performance and brevity. Follow the style of the
FESTIM documentation examples:

- One linear script per step. No classes, and no configuration layer beyond
  `parameters.py`. The only command-line argument is the name of the scenario.
- `import parameters as params`, `import festim as F`, the model is `my_model`.
- Plots use `plt.style.use("lmnt.mplstyle")` and the colours in
  `params.gas_colours`.
- Full variable names, units in comments, a short comment for anything that is
  not obvious.
- Loops and small helper functions are fine where they avoid repeating the
  same block; avoid dense one-liners.
- FESTIM 2 only (`festim=2.2`). Do not use the FESTIM 1 API (`F.Simulation`,
  `F.Trap`).

## Physics, and why it is built this way

- **Gas source.** Only transmutation in the tungsten. The beam protons have a
  range of about 1 mm and pass through the 100 micron sample. Production rate
  = flux x TENDL production cross section (MT5 x yield in the ENDF file). Most
  products are emitted at 15 to 25 MeV and leave the sample; the fraction that
  stops comes from the emission spectra and a Bethe range.
- **Hydrogen traps.** The five damage-induced traps (1.15 to 2.05 eV) and the
  creation and annealing model of Dark et al. 2024, Nucl. Fusion 64, 086026.
  H, D and T compete for them. The trap density is uniform in space, so its
  equation is solved with scipy before the FESTIM run and passed as the
  time-dependent density of an `F.ImplicitSpecies`.
- **High-temperature annealing.** The paper's annealing was fitted up to
  800 K and leaves most traps in place at 2500 K. An extra Arrhenius term
  (`high_temperature_annealing`) removes all traps near 2000 K, following
  Zibrov et al. 2020. That the traps anneal is taken as established (the
  owner's call); the values of the term are an assumption.
- **Helium.** Mobile, with one trap: one helium atom in a mono-vacancy,
  4.7 eV. The empty vacancies are an explicit species (`empty_vacancy`) with
  a creation source and annealing reactions, because their density depends
  on where the helium is. In the `helium_stabilises` scenario only the empty
  vacancies anneal; in `no_stabilisation` a reaction also frees the helium
  of a vacancy at the annealing rate. The two give helium peaks 10 K apart.
- **Re-trapping controls release.** The traps hold hundreds of appm, the gas
  a few appm. Released gas is re-trapped many times, so the release
  temperature depends on the trap density as well as the detrapping energy.
  For helium this makes the vacancy annealing the deciding input. The helium
  diffusivity cancels out of the release of trapped helium.
- **Numerics.** Trapped species are DG (`element_immobile="DG"`), and the mesh
  is graded to 1 nm at both surfaces because the mobile gas is trapped within
  a few nanometres of a surface. Both are needed for smooth trapped profiles.
  The small desorption peaks at 400 to 700 K are real (gas trapped next to the
  surface), not a tolerance problem.

## Placeholders and open questions

Marked `PLACEHOLDER` or `ASSUMPTION` in `parameters.py`:

- Damage rate (0.1 dpa/day assumed). Needs a displacement cross section for
  30 MeV protons on tungsten.
- Density and annealing of the helium trap, copied from hydrogen trap D1.
- High-temperature annealing parameters.
- Helium diffusivity.
- Isotropic emission and Bethe ranges for the retained fractions.
- No helium clustering or bubbles.

Do not present a result that depends on these as established. Say which
placeholder it rests on.

## Writing and plots

- The framing question is: how much helium is generated in the sample, how
  can it be removed to measure it, and what does that look like on a TDS.
- The report is informal, for the team: no abstract, short sentences, every
  symbol explained where it first appears.
- In every plot, check that no legend or label sits on a line.

## What not to commit

- `results/profiles_*.npz` (large) and `data/tendl/` (downloaded) are ignored.
- When the model or its results change, update `README.md`,
  `report/report.tex` and `slides/make_slides.py`, then recompile the report
  (any LaTeX engine; `tectonic report.tex` works) and rebuild the slides.
- Facility slide decks are not part of this repository.
