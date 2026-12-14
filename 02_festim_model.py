"""
Step 2: FESTIM model of the tungsten sample, in one simulation:

    1. irradiation: gases are produced in the sample, traps are created
    2. rest:        the sample waits at room temperature
    3. TDS ramp:    the temperature is ramped up, the gases desorb and the
                    traps anneal
    4. TDS hold:    the sample is held at the maximum temperature

Five gases are followed: H, D, T, He3 and He4.

The model is run for one of the two scenarios of parameters.py:

    python 02_festim_model.py helium_stabilises     (default)
    python 02_festim_model.py no_stabilisation

Results saved for the next steps, with the name of the scenario:
    results/derived_quantities_<scenario>.csv   fluxes, inventories, trap densities
    results/profiles_<scenario>.npz             concentration profiles
"""

import json
import sys

import festim as F
import numpy as np
from scipy.integrate import solve_ivp

import parameters as params

with open("results/irradiation_conditions.json") as f:
    irradiation = json.load(f)

damage_rate = irradiation["damage_rate"]  # dpa s-1

# ----------------------------------------------------------------------------
# Scenario: does a helium atom stabilise the vacancy it sits in?
# ----------------------------------------------------------------------------

if len(sys.argv) > 1:
    scenario = sys.argv[1]
else:
    scenario = "helium_stabilises"

helium_stabilises_vacancies = params.scenarios[scenario]["helium_stabilises_vacancies"]
print(f"Scenario: {scenario}")

# ----------------------------------------------------------------------------
# Timeline
# ----------------------------------------------------------------------------

irradiation_end = irradiation["irradiation_time"]
tds_start = irradiation_end + params.storage_time
ramp_duration = (
    params.tds_max_temperature - params.storage_temperature
) / params.tds_ramp_rate
hold_start = tds_start + ramp_duration
final_time = hold_start + params.tds_hold_time

# The trapped species are discontinuous (DG) from one cell to the next: they
# do not diffuse, so nothing forces them to be continuous. This avoids
# oscillations next to the surfaces, where the mobile concentration is zero.
my_model = F.HydrogenTransportProblem(element_immobile="DG")

# ----------------------------------------------------------------------------
# Temperature
# ----------------------------------------------------------------------------


def temperature(t):
    if t < irradiation_end:
        return params.irradiation_temperature
    elif t < tds_start:
        return params.storage_temperature
    elif t < hold_start:
        return params.storage_temperature + params.tds_ramp_rate * (t - tds_start)
    else:
        return params.tds_max_temperature


my_model.temperature = temperature

# ----------------------------------------------------------------------------
# Mesh
# ----------------------------------------------------------------------------

L = params.sample_thickness

# The mobile concentration is zero at the surfaces and gets trapped within a
# few nanometres, so the cells are 1 nm wide at the surfaces and grow towards
# the middle of the sample.
half_mesh = np.concatenate([[0], np.geomspace(1e-9, L / 2, num=150)])
vertices = np.concatenate([half_mesh, L - half_mesh[-2::-1]])

my_model.mesh = F.Mesh1D(vertices=vertices)

# ----------------------------------------------------------------------------
# Material and subdomains
# ----------------------------------------------------------------------------

tungsten = F.Material(D_0=params.D_0, E_D=params.E_D)

volume = F.VolumeSubdomain1D(id=1, borders=[0, L], material=tungsten)
left = F.SurfaceSubdomain1D(id=1, x=0)
right = F.SurfaceSubdomain1D(id=2, x=L)

my_model.subdomains = [volume, left, right]

# ----------------------------------------------------------------------------
# Mobile species
# ----------------------------------------------------------------------------

H = F.Species("H")
D = F.Species("D")
T = F.Species("T")
He3 = F.Species("He3")
He4 = F.Species("He4")

hydrogen_isotopes = [H, D, T]
helium_isotopes = [He3, He4]
mobile_species = hydrogen_isotopes + helium_isotopes

my_model.species = [H, D, T, He3, He4]

# ----------------------------------------------------------------------------
# Traps
# ----------------------------------------------------------------------------


def annealing_rate(trap, T):
    """Returns the annealing rate of a trap (s-1) at the temperature T: the
    annealing of Dark et al. 2024 plus the high-temperature annealing"""
    high_temperature = params.high_temperature_annealing

    rate = trap["A_0"] * np.exp(-trap["E_A"] / (F.k_B * T))
    rate += high_temperature["A_0"] * np.exp(-high_temperature["E_A"] / (F.k_B * T))

    return rate


def make_trap_density(trap):
    """Returns the density of a damage-induced trap (traps m-3) as a function
    of time, from the trap creation model of Dark et al. 2024:

        dn/dt = damage_rate * K * (1 - n / n_max) - annealing_rate * n

    The traps are created by the damage during the irradiation, and annealed
    by the temperature, mostly during the TDS. The density is the same
    everywhere in the sample, so this equation is solved here, before the
    FESTIM simulation.
    """

    def rate_of_change(t, n):
        if t <= irradiation_end:
            creation = damage_rate * trap["K"] * (1 - n / trap["n_max"])
        else:
            creation = 0
        annealing = annealing_rate(trap, temperature(t)) * n
        return creation - annealing

    solution = solve_ivp(
        rate_of_change,
        t_span=[0, final_time],
        y0=[0],
        t_eval=trap_density_times,
        method="LSODA",  # the annealing is very fast at high temperature
        max_step=10,
    )

    def trap_density(t):
        return float(np.interp(t, solution.t, solution.y[0]))

    return trap_density


# times at which the trap densities are computed
trap_density_times = np.linspace(0, final_time, num=10000)

my_model.reactions = []

# ----------------------------------------------------------------------------
# Hydrogen traps: H, D and T share the five damage-induced traps of Dark et
# al. 2024. The empty traps are an implicit species: their concentration is
# the trap density, known in advance, minus what is trapped.
# ----------------------------------------------------------------------------

# density of each trap as a function of time, by trap name
trap_densities = {
    trap["name"]: make_trap_density(trap) for trap in params.hydrogen_traps
}

for trap in params.hydrogen_traps:
    trapped_isotopes = [
        F.Species(f"{isotope.name}_trapped_{trap['name']}", mobile=False)
        for isotope in hydrogen_isotopes
    ]

    # the three isotopes compete for the same empty traps
    empty_trap = F.ImplicitSpecies(
        n=trap_densities[trap["name"]], others=trapped_isotopes
    )

    for isotope, trapped in zip(hydrogen_isotopes, trapped_isotopes):
        # mobile + empty trap <--> trapped
        reaction = F.ArrheniusReaction(
            reactant=[isotope, empty_trap],
            product=[trapped],
            # trapping is limited by the diffusion of the mobile species
            k_0=params.D_0[isotope.name]
            / (params.lattice_parameter**2 * 6 * params.w_atom_density),
            E_k=params.E_D[isotope.name],
            p_0=params.detrapping_attempt_frequency,
            E_p=trap["E_p"],
            volume=volume,
        )

        my_model.species.append(trapped)
        my_model.reactions.append(reaction)

# ----------------------------------------------------------------------------
# Helium trap: He3 and He4 are mobile, with a single trap, the vacancies.
#
# The density of empty vacancies depends on where the helium is, so it cannot
# be computed in advance like the hydrogen traps: the empty vacancies are a
# species of the model, created by a source and annealed by reactions.
#
# The two annealing terms (the one of Dark et al. 2024 and the
# high-temperature one) always apply to the empty vacancies. Whether they
# also apply to a vacancy that holds a helium atom depends on the scenario.
# ----------------------------------------------------------------------------

vacancy = params.helium_trap

annealing_terms = [
    {"A_0": vacancy["A_0"], "E_A": vacancy["E_A"]},
    params.high_temperature_annealing,
]

empty_vacancy = F.Species("empty_vacancy", mobile=False)
my_model.species.append(empty_vacancy)

# annealing of the empty vacancies: empty vacancy --> nothing
for term in annealing_terms:
    annealing = F.ArrheniusReaction(
        reactant=[empty_vacancy],
        k_0=term["A_0"],
        E_k=term["E_A"],
        volume=volume,
    )
    my_model.reactions.append(annealing)

for isotope in helium_isotopes:
    trapped = F.Species(f"{isotope.name}_trapped_vacancy", mobile=False)
    my_model.species.append(trapped)

    # mobile + empty vacancy <--> trapped
    trapping = F.ArrheniusReaction(
        reactant=[isotope, empty_vacancy],
        product=[trapped],
        k_0=params.D_0[isotope.name]
        / (params.lattice_parameter**2 * 6 * params.w_atom_density),
        E_k=params.E_D[isotope.name],
        p_0=params.detrapping_attempt_frequency,
        E_p=vacancy["E_p"],
        volume=volume,
    )
    my_model.reactions.append(trapping)

    # without stabilisation, a vacancy that holds a helium atom anneals like
    # an empty one and sets its helium free: trapped --> mobile
    if not helium_stabilises_vacancies:
        for term in annealing_terms:
            annealing = F.ArrheniusReaction(
                reactant=[trapped],
                product=[isotope],
                k_0=term["A_0"],
                E_k=term["E_A"],
                p_0=0,  # no reverse reaction
                E_p=0,
                volume=volume,
            )
            my_model.reactions.append(annealing)

# creation: same model as the hydrogen traps. During the irradiation there is
# much less helium than vacancies, so the density that sets the saturation
# is taken from the trap density equation.
vacancy_density = make_trap_density(vacancy)

vacancy_creation = F.ParticleSource(
    value=lambda t: (
        damage_rate * vacancy["K"] * (1 - vacancy_density(t) / vacancy["n_max"])
        if t <= irradiation_end
        else 0.0
    ),
    volume=volume,
    species=empty_vacancy,
)

# every species that holds a gas atom in a trap
trapped_species = [species for species in my_model.species if "trapped" in species.name]

# ----------------------------------------------------------------------------
# Sources: gas produced by nuclear reactions of the beam with the tungsten.
# Uniform through the sample, only during the irradiation.
# ----------------------------------------------------------------------------


def make_source(species):
    # atoms m-3 s-1 that stay in the sample, from step 1
    source_value = irradiation["gas"][species.name]["source"]

    return F.ParticleSource(
        value=lambda t: source_value if t <= irradiation_end else 0.0,
        volume=volume,
        species=species,
    )


my_model.sources = [make_source(species) for species in mobile_species]
my_model.sources.append(vacancy_creation)

# ----------------------------------------------------------------------------
# Boundary conditions: both surfaces are in vacuum
# ----------------------------------------------------------------------------

my_model.boundary_conditions = [
    F.FixedConcentrationBC(subdomain=surface, value=0, species=species)
    for species in mobile_species
    for surface in [left, right]
]

# ----------------------------------------------------------------------------
# Exports
# ----------------------------------------------------------------------------

# flux of each gas leaving through each surface (m-2 s-1)
flux_left = {s.name: F.SurfaceFlux(field=s, surface=left) for s in mobile_species}
flux_right = {s.name: F.SurfaceFlux(field=s, surface=right) for s in mobile_species}

# amount of each species in the sample (m-2)
totals = {s.name: F.TotalVolume(field=s, volume=volume) for s in my_model.species}

# concentration profiles through the sample (m-3), at every timestep
profiles = {s.name: F.Profile1DExport(field=s) for s in my_model.species}

my_model.exports = (
    list(flux_left.values())
    + list(flux_right.values())
    + list(totals.values())
    + list(profiles.values())
)

# ----------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------


def max_stepsize(t):
    if t < tds_start:
        return 500  # s
    elif t < hold_start:
        return 2  # s, i.e. one point every 2 K during the ramp
    else:
        return 20  # s


my_model.settings = F.Settings(atol=1e10, rtol=1e-10, final_time=final_time)

my_model.settings.stepsize = F.Stepsize(
    initial_value=1,
    growth_factor=1.1,
    cutback_factor=0.9,
    target_nb_iterations=4,
    max_stepsize=max_stepsize,
    milestones=[irradiation_end, tds_start, hold_start, final_time],
)

# ----------------------------------------------------------------------------
# Run
# ----------------------------------------------------------------------------

my_model.initialise()
my_model.run()

# ----------------------------------------------------------------------------
# Save the derived quantities
# ----------------------------------------------------------------------------

time = np.array(flux_left["H"].t)

columns = {
    "time": time,
    "temperature": [temperature(t) for t in time],
}
for gas in mobile_species:
    # desorption flux = sum of the fluxes leaving through both surfaces
    desorption = np.abs(flux_left[gas.name].data) + np.abs(flux_right[gas.name].data)

    # inventory = mobile + trapped in every trap
    inventory = np.array(totals[gas.name].data)
    for trapped in trapped_species:
        if trapped.name.startswith(f"{gas.name}_trapped"):
            inventory = inventory + np.array(totals[trapped.name].data)

    columns[f"{gas.name}_desorption"] = desorption
    columns[f"{gas.name}_inventory"] = inventory

# density of each hydrogen trap (m-3)
for name, trap_density in trap_densities.items():
    columns[f"{name}_trap_density"] = [trap_density(t) for t in time]

# density of the vacancies (m-3), averaged over the sample: empty + with helium
vacancies = np.array(totals["empty_vacancy"].data)
for trapped in trapped_species:
    if trapped.name.endswith("trapped_vacancy"):
        vacancies = vacancies + np.array(totals[trapped.name].data)
columns["vacancy_trap_density"] = vacancies / L

np.savetxt(
    f"results/derived_quantities_{scenario}.csv",
    np.column_stack(list(columns.values())),
    delimiter=",",
    header=",".join(columns.keys()),
    comments="",
)

# ----------------------------------------------------------------------------
# Save the concentration profiles
# ----------------------------------------------------------------------------

# the mobile (continuous) and trapped (discontinuous) species do not have the
# same points, so their x coordinates are saved separately
np.savez(
    f"results/profiles_{scenario}.npz",
    time=time,
    temperature=columns["temperature"],
    x_mobile=profiles["H"].x,
    x_trapped=profiles[trapped_species[0].name].x,
    **{name: np.array(profile.data) for name, profile in profiles.items()},
)
