# NEP-EM26

`nep.txt` is the trained NEP-EM26 machine-learning interatomic potential used
for the calculations reported in the associated manuscript:

> NEP-EM26: A Neuroevolution Potential for Accurate and Efficient Detonation
> Velocity Prediction in CHNO Energetic Materials

## Model information

- Format: GPUMD NEP4 with ZBL short-range repulsion
- Elements: C, N, O, H
- Radial and angular cutoffs: 5 and 4 angstrom
- Hidden neurons per element: 70
- Reference level: PBE-D3(0)
- Tested implementation: GPUMD 5.5
- SHA-256: `177d104307005f64b9abefb3827bcfcaec7b9c1b14eb9c76ecf3718a2db5e181`

The PBE-D3(0) dispersion contribution is included in the reference labels and
learned by this potential. Do not add a separate D3 correction during normal
use of the model.

## GPUMD usage

Place `nep.txt` in the simulation directory and add the following line to
`run.in`:

```text
potential nep.txt
```

The model is intended for CHNO systems. Applications outside the chemical and
thermodynamic conditions assessed in the associated manuscript should be
validated independently.
