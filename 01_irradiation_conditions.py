"""
Step 1: from the beam parameters and the TENDL nuclear data, work out the
irradiation conditions.

    - how long the irradiation lasts to reach the target damage
    - how much H, D, T, He-3 and He-4 is produced
    - with what energy they are emitted, and so how much stays in the sample
    - how much the beam heats the sample

Results:
    results/irradiation_conditions.json   inputs of the FESTIM model
    results/gas_production.png            cross sections and emission spectra
"""

import json

import endf
import matplotlib.pyplot as plt
import numpy as np

import parameters as params

# ----------------------------------------------------------------------------
# Proton flux
# ----------------------------------------------------------------------------

# protons cm-2 s-1
proton_flux = params.beam_current_density / params.elementary_charge

# ----------------------------------------------------------------------------
# Damage rate and irradiation time
# ----------------------------------------------------------------------------

# A 30 MeV proton has a range of ~1 mm in tungsten, ten times the sample
# thickness, so the damage is assumed uniform through the sample.

damage_rate = params.damage_rate / params.day  # dpa s-1
irradiation_time = params.target_damage / damage_rate  # s

# ----------------------------------------------------------------------------
# Stopping power and range of ions in tungsten (Bethe formula)
# ----------------------------------------------------------------------------


def stopping_power(energy, A, Z):
    """Stopping power (MeV cm2 g-1) of tungsten for an ion of mass number A
    and charge Z with a kinetic energy (MeV), from the Bethe formula.

    The formula is not valid below ~1 MeV per nucleon, where the stopping
    power is held constant. This only affects the last few microns of range.
    """
    energy_per_nucleon = np.maximum(energy / A, 1.0)  # MeV

    electron_mass = 0.511  # MeV
    nucleon_mass = 931.5  # MeV
    mean_excitation_energy = 727e-6  # MeV, tungsten
    w_Z, w_A = 74, 183.84

    gamma = 1 + energy_per_nucleon / nucleon_mass
    beta_squared = 1 - 1 / gamma**2

    log_term = np.log(
        2 * electron_mass * beta_squared * gamma**2 / mean_excitation_energy
    )
    return 0.307 * Z**2 * (w_Z / w_A) / beta_squared * (log_term - beta_squared)


def ion_range(energy, A, Z):
    """Range (m) in tungsten of an ion slowing down from a kinetic energy (MeV)"""
    energies = np.linspace(1e-3, energy, num=500)
    range_g_cm2 = np.trapezoid(1 / stopping_power(energies, A, Z), energies)
    return range_g_cm2 / params.w_mass_density / 100


def retained_fraction(particle_range, thickness):
    """Fraction of particles that stop inside a slab, when they are born
    uniformly through the slab, in random directions, and travel in a
    straight line over a distance particle_range."""
    if particle_range < thickness:
        return 1 - particle_range / (2 * thickness)
    else:
        return thickness / (2 * particle_range)


# ----------------------------------------------------------------------------
# Read the TENDL files
# ----------------------------------------------------------------------------

# In the TENDL files, all the proton-induced reactions are grouped in one
# reaction (MT = 5). For each emitted particle the file gives:
#   - a yield: number of particles emitted per reaction
#   - an energy spectrum, for a list of proton energies

energy_grid = np.linspace(0.25, params.proton_energy, num=120)  # MeV, for plots

gas = {}
for name, properties in params.gases.items():
    gas[name] = {
        # production cross section (mb) of natural tungsten, at the beam energy
        "cross_section": 0,
        # same, as a function of proton energy, for the plot
        "cross_section_curve": np.zeros_like(energy_grid),
        # emission spectrum at the beam energy: energies (MeV) and
        # cross sections (mb) of each energy bin, all isotopes together
        "emission_energies": [],
        "emission_cross_sections": [],
    }

for isotope, abundance in params.w_abundances.items():
    material = endf.Material(f"data/tendl/p-{isotope}.tendl")

    # cross section of the reaction (eV -> barns)
    reaction_cross_section = material.section_data[3, 5]["sigma"]
    products = material.section_data[6, 5]["products"]

    for name, properties in params.gases.items():
        # the first product with the right identifier is the emitted particle
        product = [p for p in products if p["ZAP"] == properties["ZAP"]][0]
        particle_yield = product["y_i"]

        # production cross section = reaction cross section x yield (mb)
        def production_cross_section(energy):
            energy_eV = energy * 1e6
            return 1e3 * reaction_cross_section(energy_eV) * particle_yield(energy_eV)

        cross_section = abundance * production_cross_section(params.proton_energy)
        gas[name]["cross_section"] += cross_section
        gas[name]["cross_section_curve"] += abundance * np.array(
            [production_cross_section(energy) for energy in energy_grid]
        )

        # emission spectrum, for the tabulated proton energy closest to the
        # beam energy. It is a histogram: probability density (eV-1) in each
        # bin of emitted energy.
        distribution = product["distribution"]
        proton_energies = np.array(distribution["E"]) / 1e6  # MeV
        closest = np.argmin(np.abs(proton_energies - params.proton_energy))
        spectrum = distribution["distribution"][closest]

        bin_edges = np.array(spectrum["E'"]) / 1e6  # MeV
        density = np.array(spectrum["b"])[:-1, 0] * 1e6  # MeV-1
        bin_centres = (bin_edges[:-1] + bin_edges[1:]) / 2
        probability = density * np.diff(bin_edges)
        probability /= probability.sum()

        gas[name]["emission_energies"] += list(bin_centres)
        gas[name]["emission_cross_sections"] += list(cross_section * probability)

# ----------------------------------------------------------------------------
# Gas production and retention in the sample
# ----------------------------------------------------------------------------

mb_to_cm2 = 1e-27
w_atom_density_cm3 = params.w_atom_density * 1e-6  # atoms cm-3

for name, properties in params.gases.items():
    values = gas[name]

    # atoms m-3 s-1 created in the sample
    # = flux (cm-2 s-1) x cross section (cm2) x tungsten atoms (cm-3), in m-3
    # The protons only lose ~5 % of their energy in the sample, so the cross
    # section is taken at the beam energy.
    production_rate = (
        proton_flux * values["cross_section"] * mb_to_cm2 * w_atom_density_cm3 * 1e6
    )

    # fraction that stops in the sample, averaged over the emission spectrum
    energies = np.array(values["emission_energies"])
    weights = np.array(values["emission_cross_sections"])
    fractions = [
        retained_fraction(
            ion_range(energy, properties["A"], properties["Z"]),
            params.sample_thickness,
        )
        for energy in energies
    ]
    fraction = np.average(fractions, weights=weights)

    values["mean_emission_energy"] = np.average(energies, weights=weights)
    values["production_rate"] = production_rate
    values["appm_per_dpa"] = production_rate / params.w_atom_density * 1e6 / damage_rate
    values["retained_fraction"] = fraction
    # atoms m-3 s-1 that stay in the sample: the source term for FESTIM
    values["source"] = production_rate * fraction
    # atoms m-3 in the sample at the end of the irradiation
    values["retained_concentration"] = production_rate * fraction * irradiation_time

# ----------------------------------------------------------------------------
# Beam heating
# ----------------------------------------------------------------------------

# energy lost by one proton crossing the sample, in MeV
thickness_g_cm2 = params.sample_thickness * 100 * params.w_mass_density
energy_loss = stopping_power(params.proton_energy, A=1, Z=1) * thickness_g_cm2

# W cm-2 (A cm-2 x MeV -> MW cm-2)
heat_load = params.beam_current_density * energy_loss * 1e6

# ----------------------------------------------------------------------------
# Print
# ----------------------------------------------------------------------------

proton_range = ion_range(params.proton_energy, A=1, Z=1)

print(f"Proton flux:        {proton_flux:.2e} protons cm-2 s-1")
print(f"Proton range:       {proton_range * 1e3:.2f} mm in tungsten")
print(f"Proton energy loss: {energy_loss:.1f} of {params.proton_energy} MeV")
print(f"Beam heating:       {heat_load:.0f} W cm-2")
print(f"Damage rate:        {params.damage_rate:.2f} dpa day-1")
print(f"Irradiation time:   {irradiation_time / 3600:.1f} h to {params.target_damage} dpa")
print()
print("      cross     per     mean      retained   produced   in sample")
print("      section   dpa     energy    fraction")
print("      (mb)      (appm)  (MeV)                (appm)     (appm)")
for name, values in gas.items():
    produced = values["production_rate"] * irradiation_time / params.w_atom_density * 1e6
    in_sample = values["retained_concentration"] / params.w_atom_density * 1e6
    print(
        f"{name:>4}  {values['cross_section']:7.2f}  {values['appm_per_dpa']:7.2f}  "
        f"{values['mean_emission_energy']:6.1f}  {values['retained_fraction']:9.0%}  "
        f"{produced:9.3f}  {in_sample:9.3f}"
    )
print()
print("Slide 13 of the LMNT presentation, for comparison:")
for name, appm_per_dpa in params.slide_gas_production.items():
    print(f"{name:>4}  {appm_per_dpa:16.2f} appm per dpa")

# ----------------------------------------------------------------------------
# Plot the cross sections and the emission spectra
# ----------------------------------------------------------------------------

fig, (ax_xs, ax_spectrum) = plt.subplots(ncols=2, figsize=(11, 4.5))

spectrum_bins = np.linspace(0, 40, num=41)  # MeV

for name, values in gas.items():
    ax_xs.plot(energy_grid, values["cross_section_curve"], label=name)

    ax_spectrum.hist(
        values["emission_energies"],
        bins=spectrum_bins,
        weights=values["emission_cross_sections"],
        histtype="step",
        label=name,
    )

ax_xs.axvline(params.proton_energy, color="grey", linestyle="dotted")
ax_xs.set_yscale("log")
ax_xs.set_ylim(1e-3, 1e3)
ax_xs.set_xlim(0, params.proton_energy)
ax_xs.set_xlabel("Proton energy (MeV)")
ax_xs.set_ylabel("Production cross section (mb)")
ax_xs.set_title("p + natural W, TENDL-2025")
ax_xs.legend()

ax_spectrum.set_yscale("log")
ax_spectrum.set_ylim(1e-3, 1e2)
ax_spectrum.set_xlim(0, 40)
ax_spectrum.set_xlabel("Energy of the emitted particle (MeV)")
ax_spectrum.set_ylabel("Production cross section (mb MeV$^{-1}$)")
ax_spectrum.set_title(f"Emission spectra for {params.proton_energy} MeV protons")

for ax in [ax_xs, ax_spectrum]:
    ax.grid(alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)

plt.tight_layout()
plt.savefig("results/gas_production.png", dpi=200)

# ----------------------------------------------------------------------------
# Save the inputs of the FESTIM model
# ----------------------------------------------------------------------------

results = {
    "damage_rate": damage_rate,
    "irradiation_time": irradiation_time,
    "gas": {
        name: {
            "production_rate": values["production_rate"],
            "retained_fraction": values["retained_fraction"],
            "source": values["source"],
            "retained_concentration": values["retained_concentration"],
        }
        for name, values in gas.items()
    },
}
with open("results/irradiation_conditions.json", "w") as f:
    json.dump(results, f, indent=4)

plt.show()
