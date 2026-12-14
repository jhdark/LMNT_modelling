"""
All the inputs of the LMNT tungsten TDS demo, in one place.

Values marked PLACEHOLDER are rough numbers, good enough for a demo of the
workflow, that should be replaced by a proper calculation before the results
are used for design.
"""

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

elementary_charge = 1.602e-19  # C
day = 24 * 3600  # s

# ----------------------------------------------------------------------------
# Sample: defect-free tungsten single crystal
# ----------------------------------------------------------------------------

sample_thickness = 100e-6  # m
w_atom_density = 6.3222e28  # atoms m-3
w_mass_density = 19.3  # g cm-3

# natural abundance of the tungsten isotopes
w_abundances = {
    "W180": 0.0012,
    "W182": 0.2650,
    "W183": 0.1431,
    "W184": 0.3064,
    "W186": 0.2843,
}

# ----------------------------------------------------------------------------
# Proton beam
# ----------------------------------------------------------------------------

proton_energy = 30  # MeV
beam_current_density = 100e-6  # A cm-2
target_damage = 0.1  # dpa
irradiation_temperature = 300  # K, water-cooled sample holder

# PLACEHOLDER: assumed damage rate, to be replaced by a displacement
# cross-section for 30 MeV protons on tungsten
damage_rate = 0.1  # dpa day-1

# ----------------------------------------------------------------------------
# Gases produced by transmutation
# ----------------------------------------------------------------------------

# the gases followed in the model, with their ENDF identifier (1000 Z + A),
# mass number and charge
gases = {
    "H": {"ZAP": 1001, "A": 1, "Z": 1},
    "D": {"ZAP": 1002, "A": 2, "Z": 1},
    "T": {"ZAP": 1003, "A": 3, "Z": 1},
    "He3": {"ZAP": 2003, "A": 3, "Z": 2},
    "He4": {"ZAP": 2004, "A": 4, "Z": 2},
}

# For comparison only: atoms produced per dpa at 30 MeV, read from slide 13
# of the LMNT presentation
slide_gas_production = {"H": 45, "He4": 4}  # appm dpa-1

# ----------------------------------------------------------------------------
# Thermal desorption (TDS)
# ----------------------------------------------------------------------------

storage_time = 1 * 3600  # s, time between the end of irradiation and the TDS
storage_temperature = 300  # K
tds_ramp_rate = 1  # K s-1
tds_max_temperature = 2500  # K
tds_hold_time = 1 * 3600  # s, time held at the maximum temperature

# ----------------------------------------------------------------------------
# Diffusion in tungsten
# ----------------------------------------------------------------------------

# H: Holzner et al. 2020, D and T: scaled by 1/sqrt(mass ratio)
# He4: Faney & Wirth 2014 (PLACEHOLDER, to be checked), He3: scaled by mass.
# The release of trapped helium does not depend on these values: the trapping
# rate is proportional to the diffusivity, so the two cancel out.
D_0 = {
    "H": 2.06e-7,
    "D": 2.06e-7 / 2**0.5,
    "T": 2.06e-7 / 3**0.5,
    "He3": 2.95e-8 * (4 / 3) ** 0.5,
    "He4": 2.95e-8,
}  # m2 s-1
E_D = {"H": 0.28, "D": 0.28, "T": 0.28, "He3": 0.13, "He4": 0.13}  # eV

# ----------------------------------------------------------------------------
# Traps
# ----------------------------------------------------------------------------

lattice_parameter = 1.1e-10  # m, jump distance used in the trapping rate
detrapping_attempt_frequency = 1e13  # s-1

# Damage-induced traps, from Dark et al. 2024 "Modelling neutron damage
# effects in tungsten". The trap density n is created by the damage and
# annealed by the temperature:
#
#     dn/dt = damage_rate * K * (1 - n / n_max) - A_0 * exp(-E_A / (k_B * T)) * n
#
# K: creation factor (traps m-3 dpa-1)
# n_max: saturation density (traps m-3)
# A_0: annealing pre-exponential factor (s-1)
# E_A: annealing activation energy (eV)
# E_p: detrapping energy (eV)
#
# The annealing parameters were fitted on anneals up to 800 K: on their own
# they leave most of the traps in place at 2500 K (see below).

# H, D and T share these traps
hydrogen_traps = [
    {"name": "D1", "K": 9.0e26, "n_max": 6.9e25, "A_0": 6.1838e-3, "E_A": 0.24, "E_p": 1.15},
    {"name": "D2", "K": 4.2e26, "n_max": 7.0e25, "A_0": 6.1838e-3, "E_A": 0.24, "E_p": 1.35},
    {"name": "D3", "K": 2.5e26, "n_max": 6.0e25, "A_0": 6.1838e-3, "E_A": 0.30, "E_p": 1.65},
    {"name": "D4", "K": 5.0e26, "n_max": 4.7e25, "A_0": 6.1838e-3, "E_A": 0.30, "E_p": 1.85},
    {"name": "D5", "K": 1.0e26, "n_max": 2.0e25, "A_0": 0, "E_A": 1, "E_p": 2.05},
]

# High-temperature annealing, added to the annealing of every trap above
# (D5 included) and of the helium trap below:
#
#     dn/dt = ... - A_0 * exp(-E_A / (k_B * T)) * n
#
# ASSUMPTION, not a fit. The values are chosen to follow Zibrov et al. 2020
# ("High temperature recovery of radiation defects in tungsten and its effect
# on deuterium retention", Nucl. Mater. Energy): in self-damaged tungsten
# single crystals annealed for 15 minutes, vacancy clusters are still there
# at 1900 K and all the defects are gone at 2000 K. With these values,
# 15 minutes leave 87 % of the traps at 1800 K, 34 % at 1900 K and 0.1 % at 2000 K.
high_temperature_annealing = {"A_0": 1e13, "E_A": 6.0}  # s-1, eV

# All the traps anneal near 2000 K. What is less certain is what the helium
# does to the vacancy it sits in. The model is run for two scenarios:
#
#     python 02_festim_model.py helium_stabilises
#     python 02_festim_model.py no_stabilisation
#
# helium_stabilises: a vacancy that holds a helium atom does not anneal. It
#     stays until the helium has left it, by detrapping.
# no_stabilisation: a vacancy that holds a helium atom anneals like an empty
#     one, and its helium atom is set free in the lattice.
scenarios = {
    "helium_stabilises": {
        "label": "Helium stabilises its vacancy",
        "helium_stabilises_vacancies": True,
    },
    "no_stabilisation": {
        "label": "No stabilisation",
        "helium_stabilises_vacancies": False,
    },
}

# Helium is mobile, with a single trap: one helium atom in a mono-vacancy.
# He3 and He4 share it. Helium does not go in the hydrogen traps above.
#
# Detrapping energy: 4.7 eV
#     = binding energy of helium to a vacancy (4.63 eV)
#     + migration energy of interstitial helium (0.07 eV)
# from the DFT calculations of Nguyen-Manh & Dudarev 2014 (arXiv:1408.0630),
# who compare it to an experimental value of 4.6 eV (Landolt-Bornstein).
# Becquart & Domain 2009 give a similar binding energy (4.57 eV).
# For comparison, the helium TDS model of Burwitz 2017 (IPP report 2017-11)
# uses 5.0 eV with an attempt frequency of 1e14 s-1 (DFT of Boisse et al.
# 2014): at 2500 K this gives a detrapping rate 2.5 times higher than here.
# This is the most important parameter for the question "how hot does the TDS
# need to go?".
#
# Only the empty vacancies anneal: a vacancy that holds a helium atom stays
# until the helium has left it.
#
# PLACEHOLDER: the creation and annealing of the vacancies are assumed to be
# the same as those of trap D1
helium_trap = {
    "name": "vacancy",
    "K": 9.0e26,
    "n_max": 6.9e25,
    "A_0": 6.1838e-3,
    "E_A": 0.24,
    "E_p": 4.7,
}

# ----------------------------------------------------------------------------
# Plots
# ----------------------------------------------------------------------------

# colour of each gas in the plots and gifs
gas_colours = {
    "H": "#1a4848",
    "D": "#F46036",
    "T": "#c98f00",
    "He3": "#56b4e9",
    "He4": "#b0307a",
}
