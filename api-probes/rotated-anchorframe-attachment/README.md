# Rotated AnchorFrame attachment probe

This probe qualifies the native mechanism used by Forge issue #62.

SolidCraft inline joint point/z/x values are world-space. The probe therefore:

1. creates a reusable component occurrence and a copied child occurrence;
2. creates a named native `joint.origin` on the child while it is still in its local definition pose;
3. applies a 90 degree occurrence rotation plus translation to the child;
4. creates a rigid joint from the parent inline frame to the child's named native origin;
5. inspects the resulting joint list.

Successful replay proves that SolidCraft owns the local-to-world frame update through the occurrence rotation. Forge does not compute a rotation matrix for the AnchorFrame.
