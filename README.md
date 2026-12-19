# Pulse R3 for VeloraOS

Pulse R3 builds the x86-64 kernel `6.12.122-pulse-r3-amd64` from Debian Linux
`6.12.122-1`. The package version is `6.12.122-1+pulse3`. The imported R2
build scripts are tagged `r2-import`. This tree stores the distribution's
configuration, integration code, provenance and build scripts. The source ZIP
also carries the upstream sources, Debian patches and reference image for an
offline kernel build.

## Changes from R2

* Power-efficient workqueues are on by default. The menu idle governor remains
  available with TEO as an additional option. Firmware continues to control
  thermal limits, voltage and fans.
* Task and cgroup utilization clamping allow per-workload hints. Battery and
  background launches request a maximum of 768 out of 1024. An explicit
  performance launch on recognized AC power requests a minimum of 128.
  Existing tighter bounds take priority. There is no resident policy daemon.
* New configuration covers ACPI DPTF power telemetry, AMD wireless band
  information, Lenovo WMI cameras, select Lenovo EC sensors, ASUS, Gigabyte and
  NZXT cooler sensors, and additional SDIO wireless and Bluetooth devices.
  Devices still require compatible hardware and any vendor firmware.
* The configuration keeps dynamic preemption with full preemption selected,
  250 Hz and every driver and option enabled in the R2 reference. See
  [the configuration changes](config/r2-to-r3.diff).
* [Validation results](docs/R3-VALIDATION.md) distinguish guest tests from
  measurements that require physical hardware. Files mentioning earlier
  releases under docs are historical.

## Verify and rebuild

Use Debian 13 amd64 with build-essential, dpkg-dev, perl, bc, bison, flex,
libelf-dev, libssl-dev, xz-utils, kmod, cpio, python3, openssl, gpgv and
debian-archive-keyring. Use a build and temporary directory without spaces.
Reserve several dozen GiB for extraction, compilation and packaging.

From the source ZIP, verify `sha256sum -c SHA256SUMS`. From a Git checkout,
run `scripts/fetch-inputs` to fetch the six hash-pinned kernel inputs. The
archive snapshot in provenance records the Debian metadata used for this
release. If Debian rotates an input out of its mirrors, use the offline ZIP.

```sh
scripts/verify-origin /usr/share/keyrings/debian-archive-keyring.gpg
scripts/fetch-inputs --offline
scripts/check-r3
python3 -m unittest discover -s tests
PULSE_JOBS=4 scripts/build-native source \
  packages/linux-image-6.12.122+deb13-amd64_6.12.122-1_amd64.deb \
  /var/tmp/pulse-build
```

The last command prints the package directory. Each build generates a fresh
module key unless a signing worker supplies `PULSE_MODULE_SIGNING_PEM`.
Keep the private key outside this tree. Rebuild and sign external drivers
for each kernel build. The image includes the public module certificate.
The separately packaged headers can be tested with
`scripts/test-headers HEADERS_DEB /var/tmp/test.ko`.

The optional recovery source inputs are in the offline ZIP only. To rebuild
the recovery package, check `recovery-source.SHA256SUMS` from source/recovery
and use `scripts/build-recovery source/recovery /var/tmp/recovery` on a
worker with the matching libc6-dev source version. The R3 kernel package
does not depend on this separate recovery build.

## Run workloads and inspect energy

Velora's minimal image includes pulsectl and pulse-exec. The separate
pulse-platform package also supplies Pulse Terminal and the signed app
launcher for installations with its dependencies. The workload helper
runs as the current user. It launches an app once even without a systemd
user manager.

```sh
pulsectl identity
pulsectl energy
pulsectl run battery -- program
pulsectl run --performance gaming -- program
scripts/measure-energy --seconds 900
```

Replace program with the executable and arguments. For battery comparisons,
unplug the machine and repeat the same workload, brightness, radios and thermal
conditions on R2 and R3. Compare several runs. Measurement stops if the source
changes, a battery disappears or a counter increases.

## Boot and rollback

Velora installs the signed beta through its system updater. It stages the
kernel, early drivers and root filesystem together for a single trial boot.
Keep the previous slot intact through confirmation. The Debian packages in
the separate build ZIP are developer outputs. Use the Velora updater for
a Velora installation.

The update publisher signature, the module signing certificate and firmware
trust serve different purposes. The kernel package does not carry a
production Secure Boot signature. An owner-managed Secure Boot installation
requires a complete boot image signed with a key enrolled by that owner.
The OVMF test keys are public test fixtures and must never be trusted on a
real computer. Encrypted Velora installs keep their existing owner-signing
requirement.

## Licensing

Linux licensing and the syscall exception are in [docs](docs/Linux-COPYING)
and in the supplied Linux source archive. The original package notices and
source licenses remain applicable. The local Git history includes no
publisher credentials, private signing keys or built kernel packages.
