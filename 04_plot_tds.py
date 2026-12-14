"""
Step 4: plot the TDS spectra, the annealing of the traps, and find the
temperature (and the time at the maximum temperature) needed to release all
the gas from the sample.

    results/tds.png        the temperature ramp
    results/tds_hold.png   the hold at the maximum temperature
"""

import json

import matplotlib.pyplot as plt
import numpy as np

import parameters as params

with open("results/irradiation_conditions.json") as f:
    irradiation = json.load(f)

data = np.genfromtxt("results/derived_quantities.csv", delimiter=",", names=True)

# the two parts of the TDS: the temperature ramp, then the hold
tds_start = irradiation["irradiation_time"] + params.storage_time
hold_start = (
    tds_start
    + (params.tds_max_temperature - params.storage_temperature) / params.tds_ramp_rate
)

ramp = data[(data["time"] >= tds_start) & (data["time"] <= hold_start)]
hold = data[data["time"] >= hold_start]

T = ramp["temperature"]
hold_time = (hold["time"] - hold_start) / 60  # minutes

colours = {
    "H": "tab:blue",
    "D": "tab:orange",
    "T": "tab:green",
    "He3": "tab:red",
    "He4": "tab:purple",
}


def fraction_released(part, name):
    """Fraction of the inventory at the start of the TDS that has been
    released, in one part (ramp or hold) of the TDS"""
    return 1 - part[f"{name}_inventory"] / ramp[f"{name}_inventory"][0]


# ----------------------------------------------------------------------------
# When is 99 % of each gas released?
# ----------------------------------------------------------------------------

print("99 % of the gas in the sample is released:")

for name in colours:
    released_ramp = fraction_released(ramp, name)
    released_hold = fraction_released(hold, name)

    if released_ramp[-1] >= 0.99:
        T_99 = T[np.argmax(released_ramp >= 0.99)]
        print(f"    {name:>3}: during the ramp, at {T_99:.0f} K")
    elif released_hold[-1] >= 0.99:
        t_99 = hold_time[np.argmax(released_hold >= 0.99)]
        print(
            f"    {name:>3}: after {t_99:.0f} minutes at {params.tds_max_temperature} K"
            f" ({released_ramp[-1]:.0%} released at the end of the ramp)"
        )
    else:
        print(
            f"    {name:>3}: not reached, {released_hold[-1]:.0%} released after"
            f" {hold_time[-1]:.0f} minutes at {params.tds_max_temperature} K"
        )

# ----------------------------------------------------------------------------
# The temperature ramp
# ----------------------------------------------------------------------------

# the desorption flux is plotted twice: on a linear scale, as measured in a
# TDS, and on a log scale, to see the gases and peaks with a small flux
fig, (ax_flux, ax_flux_log, ax_released, ax_traps) = plt.subplots(
    nrows=4, sharex=True, figsize=(7, 12)
)

for name, colour in colours.items():
    flux = ramp[f"{name}_desorption"]

    ax_flux.plot(T, flux, color=colour, label=name)
    ax_flux_log.plot(T, flux, color=colour)
    ax_released.plot(T, fraction_released(ramp, name), color=colour)

ax_flux.set_ylabel("Desorption flux (m$^{-2}$ s$^{-1}$)")
ax_flux.set_ylim(bottom=0)
ax_flux.legend(loc="upper right")

ax_flux_log.set_ylabel("Desorption flux (m$^{-2}$ s$^{-1}$)")
ax_flux_log.set_yscale("log")
ax_flux_log.set_ylim(1e11, 1e18)

ax_released.axhline(0.99, color="grey", linestyle="dotted")
ax_released.set_ylabel("Fraction released")

# trap densities, which decrease as the traps anneal
for trap in params.hydrogen_traps:
    density = ramp[f"{trap['name']}_trap_density"]  # m-3

    ax_traps.plot(
        T,
        density / params.w_atom_density * 1e6,
        label=f"{trap['name']} ({trap['E_p']} eV)",
    )

ax_traps.plot(
    T,
    ramp["vacancy_trap_density"] / params.w_atom_density * 1e6,
    color="black",
    linestyle="dashed",
    label=f"helium trap ({params.helium_trap['E_p']} eV)",
)

ax_traps.set_ylabel("Trap density (appm)")
ax_traps.set_ylim(bottom=0)
ax_traps.legend()
ax_traps.set_xlabel("Temperature (K)")
ax_traps.set_xlim(params.storage_temperature, params.tds_max_temperature)

for ax in [ax_flux, ax_flux_log, ax_released, ax_traps]:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig("results/tds.png", dpi=200)

# ----------------------------------------------------------------------------
# The hold at the maximum temperature
# ----------------------------------------------------------------------------

fig, ax_hold = plt.subplots(figsize=(7, 4))

for name, colour in colours.items():
    ax_hold.plot(hold_time, fraction_released(hold, name), color=colour, label=name)

ax_hold.axhline(0.99, color="grey", linestyle="dotted")
ax_hold.set_xlabel(f"Time at {params.tds_max_temperature} K (minutes)")
ax_hold.set_ylabel("Fraction released")
ax_hold.set_xlim(0, hold_time[-1])
ax_hold.set_ylim(0, 1.05)
ax_hold.legend(loc="lower right")
ax_hold.spines[["top", "right"]].set_visible(False)
ax_hold.grid(alpha=0.3)

plt.tight_layout()
plt.savefig("results/tds_hold.png", dpi=200)
plt.show()
