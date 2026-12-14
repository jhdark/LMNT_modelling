"""
Step 4: plot the TDS, and find when all the gas is released from the sample.

The two scenarios of parameters.py (helium stabilises its vacancy, or not)
only differ for helium, so the full TDS is plotted for the first one and the
helium release is compared between the two.

    results/tds.png              TDS spectra and trap densities during the ramp
    results/helium_release.png   helium release in the two scenarios
"""

import json

import matplotlib.pyplot as plt
import numpy as np

import parameters as params

plt.style.use("lmnt.mplstyle")

with open("results/irradiation_conditions.json") as f:
    irradiation = json.load(f)

# the two parts of the TDS: the temperature ramp, then the hold
tds_start = irradiation["irradiation_time"] + params.storage_time
hold_start = (
    tds_start
    + (params.tds_max_temperature - params.storage_temperature) / params.tds_ramp_rate
)

# results of each scenario, split in ramp and hold
ramp = {}
hold = {}
for scenario in params.scenarios:
    data = np.genfromtxt(
        f"results/derived_quantities_{scenario}.csv", delimiter=",", names=True
    )
    ramp[scenario] = data[(data["time"] >= tds_start) & (data["time"] <= hold_start)]
    hold[scenario] = data[data["time"] >= hold_start]


def fraction_released(scenario, part, name):
    """Fraction of the inventory at the start of the TDS that has been
    released, in one part (ramp or hold) of the TDS of a scenario"""
    inventory_at_start = ramp[scenario][f"{name}_inventory"][0]
    return 1 - part[scenario][f"{name}_inventory"] / inventory_at_start


# ----------------------------------------------------------------------------
# Where is the desorption peak of each gas, and when is 99 % of it released?
# ----------------------------------------------------------------------------

for scenario, description in params.scenarios.items():
    print(description["label"])

    for name in params.gas_colours:
        T = ramp[scenario]["temperature"]
        T_peak = T[np.argmax(ramp[scenario][f"{name}_desorption"])]

        released_ramp = fraction_released(scenario, ramp, name)
        released_hold = fraction_released(scenario, hold, name)

        if released_ramp[-1] >= 0.99:
            T_99 = T[np.argmax(released_ramp >= 0.99)]
            print(f"    {name:>3}: peak at {T_peak:.0f} K, 99 % released at {T_99:.0f} K")
        elif released_hold[-1] >= 0.99:
            minutes = (hold[scenario]["time"] - hold_start) / 60
            t_99 = minutes[np.argmax(released_hold >= 0.99)]
            print(
                f"    {name:>3}: 99 % released after {t_99:.0f} minutes at"
                f" {params.tds_max_temperature} K"
            )
        else:
            print(f"    {name:>3}: {released_hold[-1]:.0%} released after the hold")

# ----------------------------------------------------------------------------
# TDS spectra and trap densities during the ramp, first scenario
# ----------------------------------------------------------------------------

scenario = "helium_stabilises"
T = ramp[scenario]["temperature"]

fig, (ax_flux, ax_flux_log, ax_traps) = plt.subplots(
    nrows=3, sharex=True, figsize=(7.5, 9.5)
)

# the desorption flux is plotted twice: on a linear scale, as measured in a
# TDS, and on a log scale, to see the small peaks
for name, colour in params.gas_colours.items():
    flux = ramp[scenario][f"{name}_desorption"]
    ax_flux.plot(T, flux / 1e16, color=colour, label=name)
    ax_flux_log.plot(T, flux, color=colour)

# trap densities, which decrease as the traps anneal
for trap in params.hydrogen_traps:
    density = ramp[scenario][f"{trap['name']}_trap_density"]  # m-3
    ax_traps.plot(
        T,
        density / params.w_atom_density * 1e6,
        label=f"{trap['name']} ({trap['E_p']} eV)",
    )
ax_traps.plot(
    T,
    ramp[scenario]["vacancy_trap_density"] / params.w_atom_density * 1e6,
    color="black",
    linestyle="dashed",
    label=f"helium trap ({params.helium_trap['E_p']} eV)",
)

ax_flux.set_title(f"TDS at {params.tds_ramp_rate} K/s")
ax_flux.set_ylabel("Desorption flux\n(10$^{16}$ m$^{-2}$ s$^{-1}$)")
ax_flux.set_ylim(bottom=0)
ax_flux.legend(loc="upper left")

ax_flux_log.set_title("Same, on a log scale")
ax_flux_log.set_ylabel("Desorption flux\n(m$^{-2}$ s$^{-1}$)")
ax_flux_log.set_yscale("log")
ax_flux_log.set_ylim(1e11, 1e18)

ax_traps.set_title("Traps left in the sample")
ax_traps.set_ylabel("Trap density (appm)")
ax_traps.set_ylim(0, 1000)
ax_traps.set_xlabel("Temperature (K)")
ax_traps.set_xlim(params.storage_temperature, params.tds_max_temperature)
ax_traps.legend(loc="upper right", ncols=2)

plt.savefig("results/tds.png")

# ----------------------------------------------------------------------------
# Helium release in the two scenarios
# ----------------------------------------------------------------------------

fig, (ax_flux, ax_released) = plt.subplots(ncols=2, sharex=True, figsize=(11, 4.5))

for scenario, description in params.scenarios.items():
    T = ramp[scenario]["temperature"]

    ax_flux.plot(T, ramp[scenario]["He4_desorption"] / 1e16)
    ax_released.plot(
        T, fraction_released(scenario, ramp, "He4"), label=description["label"]
    )

ax_flux.set_title("He4 desorption flux")
ax_flux.set_xlabel("Temperature (K)")
ax_flux.set_ylabel("Desorption flux (10$^{16}$ m$^{-2}$ s$^{-1}$)")
ax_flux.set_xlim(1800, params.tds_max_temperature)
ax_flux.set_ylim(bottom=0)

ax_released.set_title("Fraction of the He4 released")
ax_released.set_xlabel("Temperature (K)")
ax_released.set_ylim(0, 1.05)

# legend above the two plots, so that it does not cover the curves
fig.legend(loc="outside upper center", ncols=2)

plt.savefig("results/helium_release.png")
plt.show()
