# Home Assistant staging and comparison

This development branch contains a small, allowlisted set of IWR controls,
including the HP000 bivalence temperature. Other installer and protection
parameters remain read-only. The unrestricted debug-write service is disabled.
No live write test on the owner's appliance has been performed. See the
[German staging guide](HA_STAGING.de.md) for the detailed installation steps.

The upstream integration and this fork use the same Home Assistant domain,
`broetje_heating`. Do not install them as separate live integrations against
one gateway. Compare before and after using the existing config entry.

## Git-only installation

1. Back up Home Assistant and the existing integration files. Record the
   current entity list and values privately.
2. Check out the reviewed Git commit, copy
   `custom_components/broetje_heating/` into the existing HA configuration,
   and restart Home Assistant. Do not create a second Brötje config entry.
3. Check logs and representative appliance, DHW, hybrid and zone values.
   Compare the HP000 raw word and displayed temperature against the appliance
   display before relying on the control. Do not perform a live write as a
   staging test.

No ZIP package is produced. Private diagnostics remain outside Git.
