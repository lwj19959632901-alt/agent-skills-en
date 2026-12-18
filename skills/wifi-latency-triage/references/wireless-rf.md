# Wireless RF Deep-Dive Module (load on demand)

Load only when the triage gate places the bottleneck on the "device ↔ gateway" wireless segment. All commands are read-only.

## 1. Close read of RF state

Extract from `netsh wlan show interfaces`:
- Band (2.4/5 GHz), channel, channel width (20/40/80/160 MHz);
- Signal strength, receive/transmit rate (negotiated rate);
- Radio type (802.11ax/ac/n).

From `netsh wlan show networks mode=bssid`, extract for every neighbor: channel, channel width, signal strength.

## 2. High-frequency tail sampling (catch periodic spikes)

Wireless stutter often shows up as ~0.5 s periodic frequency-hopping/backoff spikes; a 1 s interval average smooths them away.
Ping the gateway 40 times at ~100 ms intervals and compute avg / max / stddev:

```powershell
$gw = "<gateway IP>"
$r = 1..40 | ForEach-Object {
  (Test-Connection $gw -Count 1).ResponseTime
  Start-Sleep -Milliseconds 100
}
$avg = ($r | Measure-Object -Average).Average
$max = ($r | Measure-Object -Maximum).Maximum
$std = [math]::Sqrt((($r | ForEach-Object { ($_-$avg)*($_-$avg) }) | Measure-Object -Average).Average)
"avg=$avg max=$max stddev=$std"
```

Interpretation: max far above avg with high stddev → periodic spikes present; proceed to Step 3 to find the mechanism.

## 3. Spectrum congestion and channel matching

- **Channel collisions**: does the current channel overlap with strong-signal neighbors?
- **The 160 MHz trap**: a neighbor running 160 MHz consumes all channels 36–64 in the lower 5 GHz band; if the local NIC tops out at 80 MHz, enabling 160 MHz yields zero speed gain while raising the noise floor and co-channel interference.
- **DFS radar channels**: DFS channels such as 52–64 force a frequency hop on radar detection, causing spikes.
- **The auto-channel trap**: many routers in "auto mode" pick only 36–64 to accommodate 160 MHz, excluding the clean 149–165 upper band.

## 4. System-level RF/bus mechanisms (Windows)

- **NIC power saving**: Device Manager → NIC → Power Management; "Allow the computer to turn off this device to save power" causes wake-up latency. PCIe ASPM deep sleep behaves the same way.
- **Wi-Fi Direct virtual adapters**: an active Microsoft Wi-Fi Direct Virtual Adapter in `Get-NetAdapter` occupies RF time.
- **Bluetooth coexistence**: 2.4 GHz shares spectrum with Bluetooth and interferes.

## 5. Module conclusion output

List: must-change items (e.g. move to a clean 149–165 channel, disable NIC power saving) / optional items / do-not-touch items (a stable 2.4 GHz IoT network).
Hand back to the core layer's closing flow; make minimal changes after user confirmation.
