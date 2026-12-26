# v6_switch3 (v6_switch2 + hold-and-fade)
- As v6_switch2 (recovery net up to 5.5 m/s, gallop from 5.75, gallop below 4.25, brake switches to the gallop at once), with
  pc-a's hold-and-fade: during a 0.2 s cross-fade only the incoming net runs; its action is blended with the outgoing net's last
  action, frozen at the switch. The outgoing net only ticks its heading filter. One network per step at all times.
- policy.pt md5 04db6637b2a55650ed7eaae7cd8b2e86 (unpadded; optimize_pi.py applies unchanged).
