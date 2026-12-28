# Made models for the low-poly look

Put the user's models here as `.glb` (see `src/view/lowpoly/lowpoly_models.gd`). Any that are
missing are built in code instead.

- `house_a.glb` .. `house_d.glb`: town houses (the town screen's far houses)
- `factory_small.glb`, `factory_large.glb`: the town's factories
- `castle.glb`: the harbor's fort, standing and undamaged (its damage, scaffolding and ruin stay built)
- `kontor.glb`: the harbor's kontor

Low-poly and flat-shaded, under about 5,000 triangles each; Y up, the origin at the middle of the
base, the front towards +Z. Each is fitted by its width, so its units do not matter.
