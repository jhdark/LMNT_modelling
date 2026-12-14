"""
Step 4: plot the TDS of the two scenarios (traps anneal near 2000 K, or traps
survive), and find when all the gas is released from the sample.

    results/tds.png              TDS spectra and trap densities during the ramp
    results/helium_release.png   helium released during the ramp and the hold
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


def minutes_in_hold(scenario):
    return (hold[scenario]["time"] - hold_start) / 60


# ----------------------------------------------------------------------------
# When is 99 % of each gas released?
# ----------------------------------------------------------------------------

for scenario, description in params.scenarios.items():
    print(f"{description['label']}: 99 % of the gas is released")

    for name in params.gas_colours:
        released_ramp = fraction_released(scenario, ramp, name)
        released_hold = fraction_released(scenario, hold, name)

        if released_ramp[-1] >= 0.99:
            T_99 = ramp[scenario]["temperature"][np.argmax(released_ramp >= 0.99)]
            print(f"    {name:>3}: during the ramp, at {T_99:.0f} K")
        elif released_hold[-1] >= 0.99:
            t_99 = minutes_in_hold(scenario)[np.argmax(released_hold >= 0.99)]
            print(
                f"    {name:>3}: after {t_99:.0f} minutes at"
                f" {params.tds_max_temperature} K"
                f" ({released_ramp[-1]:.0%} released at the end of the ramp)"
            )
        else:
            print(
                f"    {name:>3}: not reached,"
                f" {released_hold[-1]:.0%} released at the end of the hold"
            )

# ----------------------------------------------------------------------------
# TDS spectra and trap densities during the ramp: one column per scenario
# ----------------------------------------------------------------------------

fig, axes = plt.subplots(nrows=3, ncols=2, sharex=True, sharey="row", figsize=(11, 9))

for column, (scenario, description) in enumerate(params.scenarios.items()):
    ax_flux, ax_flux_log, ax_traps = axes[:, column]
    T = ramp[scenario]["temperature"]

    # the desorption flux is plotted twice: on a linear scale, as measured in
    # a TDS, and on a log scale, to see the small peaks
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

    ax_flux.set_title(description["label"])
    ax_flux.set_ylim(bottom=0)
    ax_flux_log.set_yscale("log")
    ax_flux_log.set_ylim(1e11, 1e18)
    ax_traps.set_ylim(bottom=0)
    ax_traps.set_xlabel("Temperature (K)")
    ax_traps.set_xlim(params.storage_temperature, params.tds_max_temperature)

axes[0, 0].set_ylabel("Desorption flux (10$^{16}$ m$^{-2}$ s$^{-1}$)")
axes[1, 0].set_ylabel("Desorption flux (m$^{-2}$ s$^{-1}$)")
axes[2, 0].set_ylabel("Trap density (appm)")
axes[0, 1].legend()
axes[2, 0].legend(loc="lower left")

plt.savefig("results/tds.png")

# ----------------------------------------------------------------------------
# Helium released during the ramp, then during the hold
# ----------------------------------------------------------------------------

fig, (ax_ramp, ax_hold) = plt.subplots(
    ncols=2, sharey=True, figsize=(11, 4.5), width_ratios=[1.5, 1]
)

for scenario, description in params.scenarios.items():
    ax_ramp.plot(
        ramp[scenario]["temperature"],
        fraction_released(scenario, ramp, "He4"),
        label=description["label"],
    )
    ax_hold.plot(minutes_in_hold(scenario), fraction_released(scenario, hold, "He4"))

for ax in [ax_ramp, ax_hold]:
    ax.axhline(0.99, color="grey", linestyle="dotted", linewidth=1)

ax_ramp.set_title(f"Ramp at {params.tds_ramp_rate} K/s")
ax_ramp.set_xlabel("Temperature (K)")
ax_ramp.set_ylabel("Fraction of the helium released")
ax_ramp.set_xlim(1400, params.tds_max_temperature)
ax_ramp.set_ylim(0, 1.05)
ax_ramp.legend(loc="center left")

ax_hold.set_title(f"Hold at {params.tds_max_temperature} K")
ax_hold.set_xlabel("Time in the hold (minutes)")
ax_hold.set_xlim(0, params.tds_hold_time / 60)

plt.savefig("results/helium_release.png")
plt.show()
