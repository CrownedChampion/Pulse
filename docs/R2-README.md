# Pulse R2 for VeloraOS R18

Pulse R2 builds on Debian Linux 6.12.118-1 for amd64. Its package release is
`6.12.118-1+pulse2` and its kernel release is `6.12.118-pulse-r2-amd64`.
R2 builds Debian's full driver configuration, enables the MLX90635 sensor
driver used by live R18, and stages the 12 drivers identified as missing from
early boot. The bundle includes matching headers, Pulse Terminal and
recovery packages, source archives, and a Debian-signed fallback.

Use [the Velora R18 implementation guide](VELORA-R18.md) for the staging,
parity, signing, and rollback procedure. Production boots require an EFI
payload signed by Velora's approved signing process and verified against the
deployed trust chain. The native image in this bundle is for integration and
signing. Its kernel modules have embedded signatures tied to the certificate
built into that kernel. EFI image signing uses a separate certificate.

## Verify the download

Run the checksum check from the extracted directory.

```sh
sha256sum -c SHA256SUMS
```

The `provenance` directory holds the Debian Security signature and indexes
for the base source and signed fallback, along with the input hashes.
`results/R18-VALIDATION.md` records what the release build verified.

## Build from source

Use a Debian 13 amd64 build worker with build-essential, bc, bison, flex,
libelf-dev, libssl-dev, xz-utils, kmod, cpio, dpkg-dev, python3 and openssl.
Reserve room for the unpacked sources and several gigabytes of build output.

```sh
PULSE_JOBS=4 ./scripts/build-native source \
  packages/linux-image-6.12.118+deb13-amd64_6.12.118-1_amd64.deb \
  ./build
```

The kernel uses dynamic preemption with full preemption as its default and
Debian's 250 Hz tick. Use the separate boot entry with `preempt=voluntary`
for an isolated comparison. The R2 build omits DWARF and BTF data, as did
R17.6. Use the signed Debian image where BTF-based tooling is required.

A source build generates a fresh module key by default. On a signing worker,
set `PULSE_MODULE_SIGNING_PEM` to the existing private key and X.509
certificate in one PEM to sign modules with that identity. Keep the PEM
outside the bundle. For Velora's UKI flow, assemble and sign the final
kernel, initramfs and command-line payload as described in the guide. The
`PULSE_PE_SIGNING_KEY` and `PULSE_PE_SIGNING_CERT` environment variables
support direct EFI kernel signing at package time on workers with
sbsigntool.

To rebuild recovery, install the bundled glibc source version for
`libc6-dev` and run `./scripts/build-recovery source/recovery ./build`.

## Pulse Terminal and performance

Add `pulse-platform` to the Velora image and link the desktop shortcut to
`pulse-terminal.desktop`. Pulse Terminal uses the regular logged-in shell
and provides short commands for files, hardware, security and profiles.
Type `help` or `help profile`.

```text
profile --performance gaming /path/to/game
```

The performance mode applies higher relative CPU and I/O weights to the
selected workload during contention. It requests a temporary performance
hold on known AC power when power-profiles-daemon supports it. R17.6 workload
and boot measurements are included as historical evidence. See
[the performance guide](PERFORMANCE-R17.6.md) for how to repeat measurements
on the target R18 hardware before choosing defaults.

Use `pulsectl identity` for the native Settings label, `pulsectl hardware
--watch` for live device information, `pulsectl files` for the read-only
storage catalog, and `pulsectl audit --native` for product diagnostics.
Linux tools can continue to inspect the standard kernel release and OS
metadata. Use `pulsectl guard --help` for the signed offline CLI
application policy.
