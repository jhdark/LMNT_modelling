"""
Step 3: plot what happens in the sample during the irradiation, as it is
damaged up to the target dpa:

    - the amount of each gas produced, and the amount held in the sample
    - the density of the damage-induced traps
"""

import json

import matplotlib.pyplot as plt
import numpy as np

import parameters as params

with open("results/irradiation_conditions.json") as f:
    irradiation = json.load(f)

damage_rate = irradiation["damage_rate"]  # dpa s-1
irradiation_end = irradiation["irradiation_time"]  # s

data = np.genfromtxt("results/derived_quantities.csv", delimiter=",", names=True)

# only keep the irradiation part of the simulation
during_irradiation = data["time"] <= irradiation_end
t = data["time"][during_irradiation]
t_hours = t / 3600

colours = {
    "H": "tab:blue",
    "D": "tab:orange",
    "T": "tab:green",
    "He3": "tab:red",
    "He4": "tab:purple",
}

fig, (ax_gas, ax_traps) = plt.subplots(nrows=2, sharex=True, figsize=(7, 8))

# ----------------------------------------------------------------------------
# Gas produced and gas held in the sample
# ----------------------------------------------------------------------------

# conversion from an inventory (m-2) to a concentration in the sample (appm)
to_appm = 1e6 / (params.sample_thickness * params.w_atom_density)

for name, colour in colours.items():
    # produced by the beam (atoms m-3 s-1 -> appm)
    production_rate = irradiation["gas"][name]["production_rate"]
    produced = production_rate * t / params.w_atom_density * 1e6

    # held in the sample, from the FESTIM model
    in_sample = data[f"{name}_inventory"][during_irradiation] * to_appm

    ax_gas.plot(t_hours, produced, color=colour, linestyle="dashed")
    ax_gas.plot(t_hours, in_sample, color=colour, label=name)

ax_gas.set_yscale("log")
ax_gas.set_ylim(1e-4, 1e2)
ax_gas.set_ylabel("Gas concentration (appm)")
ax_gas.set_title("dashed: produced by the beam, solid: held in the sample")
ax_gas.legend(ncols=5, loc="lower right")

# ----------------------------------------------------------------------------
# Trap densities: trap creation model of Dark et al. 2024
# ----------------------------------------------------------------------------

for trap in params.hydrogen_traps:
    density = data[f"{trap['name']}_trap_density"][during_irradiation]  # m-3

    ax_traps.plot(
        t_hours,
        density / params.w_atom_density * 1e6,
        label=f"{trap['name']} ({trap['E_p']} eV)",
    )

ax_traps.set_ylabel("Trap density (appm)")
ax_traps.set_xlabel("Irradiation time (h)")
ax_traps.set_xlim(0, irradiation_end / 3600)
ax_traps.set_ylim(bottom=0)
ax_traps.legend()

# second x axis showing the damage
ax_damage = ax_gas.secondary_xaxis(
    "top",
    functions=(
        lambda hours: hours * 3600 * damage_rate,
        lambda damage: damage / damage_rate / 3600,
    ),
)
ax_damage.set_xlabel("Damage (dpa)")

for ax in [ax_gas, ax_traps]:
    ax.spines[["right"]].set_visible(False)
    ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig("results/irradiation.png", dpi=200)
plt.show()
