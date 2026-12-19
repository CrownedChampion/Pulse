# Integrate Pulse R2 into VeloraOS R18

Build and test a separate R18 boot entry before changing the live default. This bundle supplies the broad-driver Pulse kernel, matching headers, source and integration tools. The proprietary VeloraOS image, updater configuration and release keys stay in the owner's release environment.

| Item | Identifier |
|---|---|
| Live baseline in the supplied R18 report | Sequence 32, `6.12.74+deb13+1-amd64` |
| Pulse R2 native kernel | `6.12.118-pulse-r2-amd64` |
| Pulse R2 image and headers package version | `6.12.118-1+pulse2` |
| Native display name | **Pulse R2** |
| Debian security source | `6.12.118-1` |
| Stock signed Debian alternate | `6.12.118+deb13-amd64` |

## Interpret the sequence 32 report

The supplied report found 4,417 modules in the current sequence 32 kernel and 54 in its early boot inventory. The previous 512-module Pulse candidate lacked 3,908 current module names and 12 early names. Its PE certificate table was empty. Keep that earlier candidate out of the R18 promotion path.

The report found all 54 early module names in the stock Debian alternate's available module inventory and listed `mlx90635` as one unmatched current module name. The R2 build enables `CONFIG_MLX90635=m` from the same maintained source. Verify the alternate's regenerated initramfs and acceptance under the actual Velora boot trust chain before adding it as a recovery entry. Check sensor support on devices that rely on it.

The report's PE certificate offsets and sizes show the presence or absence of a certificate table. Release acceptance requires authenticating the actual boot object and checking that the target firmware and bootloader trust its signer. Module signatures and PE signatures are separate gates.

R2 uses the broad Debian driver configuration with Pulse tuning. Its build omits BTF debug metadata. Include a BTF requirement in the deployment gate if Velora relies on tools that need it.

## Freeze the working boot assets

Verify the bundle digest from the delivery channel, then run `sha256sum -c SHA256SUMS` from the extracted release folder. Use the existing R18 release pipeline to identify the exact currently deployed boot payload. Record the release sequence, previous boot entry ID, kernel, initramfs, EFI artifacts, root slot, storage and encryption mode, boot arguments, and required firmware and DKMS packages.

Read the old initramfs and kernel from the known-good sequence 32 deployment. The report gives separate hashes for the boot payload and the kernel.

| Sequence 32 artifact | SHA-256 |
|---|---|
| Boot payload | `aadc88d4c1f2f286c1ce57ad28720856a4eb6bcb502a4ef1b5cec003b2409591` |
| Kernel | `7cea037020729ded30667b7002bdadd24ced6e4f93456f62ad2a3922d56b7cc3` |

Keep the exact sequence 32 assets for the supplied parity check. If the live installation has moved on, also capture the same evidence from its current known-good release and check compatibility against that release before a rollout. Preserve its boot entry and assets, and confirm recovery media can reach the local system offline. Keep the old default during installation because a package hook can regenerate the boot menu. Use Velora's own inactive-slot workflow where the updater manages slots.

## Stage the candidate and check early boot

Run these commands in Bash from the bundle directory on a disposable R18 clone.

```bash
release=6.12.118-pulse-r2-amd64
version=6.12.118-1+pulse2
image="./packages/linux-image-${release}_${version}_amd64.deb"
headers="./packages/linux-headers-${release}_${version}_amd64.deb"
platform=./packages/pulse-platform_1.0.0~r18_amd64.deb
recovery=./packages/pulse-recovery_1.0.0~r18_amd64.deb

test -f "$image" && test -f "$headers"
test -f "$platform" && test -f "$recovery"
./scripts/inspect-r17 "$image"
```

Set `reference_image` to the original `linux-image-6.12.74+deb13+1-amd64`
`6.12.74-2` package from the R18 build cache or an authenticated Debian
archive. The checker pins the package hash from the matching Debian build.
Compare inventories before installing the candidate.

```bash
./scripts/check-r18-parity package "$reference_image" "$image"
```

This compares the package against the authentic reference. The twelve early names in the report are a partial inventory. Leave the full early-payload check open until the actual initramfs files are available.

Confirm the available space on `/boot`, the EFI system partition and both OS slots. Set and verify the known-good boot default before package installation. Install the platform and recovery packages first so the candidate kernel hooks pick up their initramfs changes. Review each apt simulation and stop if it proposes removing a working kernel, bootloader, or dependency required by the live slot.

```bash
sudo apt-get -s --no-remove install "$platform" "$recovery"
sudo apt-get -s --no-remove install "$image" "$headers"
sudo apt-get --no-remove install "$platform" "$recovery"
sudo apt-get --no-remove install "$image" "$headers"
```

The recovery package requires `libc6` at `2.41-12+deb13u5` or newer. If the transaction updates userspace, use the configured signed repositories and include that change in the slot rollback test. A kernel-only rollback cannot revert a userspace upgrade on the same root filesystem.

Build any required out-of-tree modules against the new headers and sign them using the target kernel's existing module trust design. Verify vermagic and signer for each required driver. Rebuild from the module sources instead of migrating existing binaries from another release.

```bash
sudo dkms autoinstall -k "$release"
dkms status -k "$release"
modinfo -k "$release" -F vermagic "$driver"
modinfo -k "$release" -F signer "$driver"
```

Run the DKMS commands where DKMS is in use. Set `driver` separately to each required module name. Check the candidate's dependency path and required firmware against the clone's actual hardware. Build the candidate initramfs using the same storage, cryptography, filesystem and firmware policy as the current R18 payload. With initramfs-tools, use `update-initramfs -u -k "$release"` for an existing image or `-c` for its first creation. The installed image's release is the authoritative module directory.

Build the candidate initramfs first, then verify it again at the actual signed payload boundary. For a UKI, this means checking the exact signed UKI and the initramfs it contains. For separate boot files, check the signed kernel and the deployed initramfs selected by that same entry.

### Required early-module review

The report identifies the following missing early drivers.

- `bochs`, `drm_vram_helper` and `isofs`
- `crc32_generic` and `crc32_pclmul`
- `cqhci`, `mmc_core`, `sdhci`, `sdhci_acpi` and `sdhci_pci`
- `ufshcd_core` and `ufshcd_pci`

Review each name against the actual R2 module tree and the early image. The checker requires the reference loadable and built-in inventories in their respective categories. Treat a missing or reclassified driver as a parity failure and resolve it before rollout. Check root and recovery boot on the real controllers, including the correct NVMe, MMC, SDHCI, UFS, or removable installation media paths for each device class.

The R2 platform package stages these twelve drivers and their dependencies in an initramfs-tools image as needed without force-loading them. Inspect the early image for required crypto, LUKS or mapper support, input, framebuffer, CPU microcode and firmware in addition to the module names. Use `/etc/initramfs-tools/pulse-early-modules` for verified modular drivers that the generator needs to include. Rebuild through the actual R18 hook stack after changing that list. Test the standard initramfs first. Save opt-in startup tuning for a separate one-shot trial after parity and rollback pass.

## Sign and verify what the boot manager loads

Use the owner-approved Secure Boot signing environment. The bundle's native image is intended for owner signing. Verify the signed output against the approved public certificate, then confirm the real R18 trust chain accepts it. Keep keys in the release environment.

The signing helper uses `sbsign`, OpenSSL and binutils. It accepts an unsigned x86-64 EFI kernel or UKI and a matching RSA private key and public certificate. Set `signed_boot` to an unused destination in an existing directory.

```bash
./scripts/sign-r18-boot "$unsigned_boot" "$owner_cert" "$owner_key" "$signed_boot"
sbverify --cert "$owner_cert" "$signed_boot"
sha256sum "$signed_boot"
```

For a UKI, assemble the final kernel, initramfs, command line and approved microcode together before signing. After signing, verify the exact copy staged in the EFI system partition. Rebuild and sign a new UKI after changing any included component. For a separate kernel and initramfs workflow, use the R18 release process to protect the initramfs and boot configuration. Signing the kernel PE alone does not cover those separate files.

For a systemd-stub deployment, the following example assumes the approved
microcode is already in the staged initramfs. Set `candidate_cmdline` from
the R18 slot config, including its root device and any encryption arguments.
Use an approved, unsigned stub and a fresh output path.

```bash
ukify build --stub "$approved_stub" --linux "/boot/vmlinuz-$release" \
  --initrd "/boot/initrd.img-$release" --cmdline "$(cat "$candidate_cmdline")" \
  --output "$unsigned_boot"
./scripts/sign-r18-boot "$unsigned_boot" "$owner_cert" "$owner_key" "$signed_uki"
```

### Run the exact-payload parity check

Set `reference_kernel`, `reference_initrd` and `reference_modules` to the corresponding sequence 32 files and module directory from the frozen deployed payload. Use `candidate_modules` for the installed R2 module directory and `signed_uki` for the exact candidate to stage. Pass the signer's public certificate to the checker.

```bash
./scripts/check-r18-parity boot \
  --reference-modules "$reference_modules" \
  --candidate-modules "$candidate_modules" \
  --reference-kernel "$reference_kernel" \
  --reference-initrd "$reference_initrd" \
  --candidate-uki "$signed_uki" \
  --trusted-cert "$owner_cert"
```

For separate kernel and initramfs files, replace `--candidate-uki "$signed_uki"` with `--candidate-kernel "$signed_vmlinuz" --candidate-initrd "$candidate_initrd"`. Use the authenticated deployed pair. The checker authenticates the signed kernel and inventories the separate initramfs. The release pipeline must establish the integrity of the separate initramfs.

The boot check pins the supplied sequence 32 kernel and reads all 54 early entries from the reference initramfs. It verifies those drivers, early firmware paths, module indexes and the candidate's declared early driver dependencies. Verify the report's outer boot payload hash through the owner's existing pipeline. Keep the final verification output with the signed deployment records. Ensure the candidate still passes when read from the final staging location, and confirm firmware acceptance during the one-shot test.

Publish the exact signed payload hashes and kernel release through the existing R18 manifest and updater signing process after acceptance. Keep the live sequence in place during the trial. Allocate any promoted sequence through the existing release pipeline and observe its rollback authorization rules.

## Use a one-shot boot and prove recovery

Identify the exact old and new entry IDs as `fallback_id` and `candidate_id`. Check that the signed payload path, root slot and boot arguments match the candidate entry.

Use the following commands when GRUB has `GRUB_DEFAULT=saved` and writable environment storage.

```bash
sudo grub-set-default "$fallback_id"
sudo grub-reboot "$candidate_id"
sudo grub-editenv list
```

Use these commands with systemd-boot.

```bash
sudo bootctl list
sudo bootctl set-default "$fallback_id"
sudo bootctl set-oneshot "$candidate_id"
sudo bootctl status
```

Use the current console menu if the deployed bootloader or storage layout cannot persist one-shot state safely. Boot the candidate on the clone, confirm the exact running release via `uname -r`, and test an offline cold return to the known-good entry. If the candidate hangs, use the existing recovery path to power cycle and start the known-good entry. Where Velora uses A/B slots, exercise a failed-candidate rollback through the updater and verify user data.

| Gate | Evidence before promotion |
|---|---|
| Trust | Verify the deployed artifact hash, certificate, Secure Boot firmware state and kernel lockdown on the target. Verify signed in-tree and required external modules load. |
| Early hardware | Reconcile the sequence 32 early drivers against the actual candidate payload. Test cold root unlock, internal and recovery storage, graphics and USB input on representative hardware. |
| Normal hardware | Confirm firmware, graphics, external display, audio, Wi-Fi, Bluetooth, suspend and resume. Verify any required DKMS drivers on the new ABI. |
| Rollback | Start the old entry offline after a candidate trial. Prove failed-candidate recovery before changing the default. |
| Platform | Confirm the native kernel label, Terminal, storage catalog, device events, workload profiles, security policy and early recovery screen where they are integrated. |
| Performance | Compare startup and energy on matched devices. Try optional tuning on its own boot entry after the standard path passes. |

## Carry over the Velora interfaces

In native Settings, use the **Pulse R2** display name returned by `pulsectl identity` and the kernel release for support diagnostics. Use `pulsectl audit --native` for native security status and leave Linux compatibility identifiers available to applications. Point the desktop launcher at `pulse-terminal.desktop`. Test `pulsectl hardware --watch` in the existing native device view and use `pulsectl files` for the storage catalog.

Retest the power and workload profiles in the real logged-in R18 session. The branded BusyBox hook matches the applet set and rescue shell from BusyBox `1:1.37.0-6+b9`. If the image generator uses a newer BusyBox, preserve it and qualify branding against its source and configuration. Test the actual signed early environment by entering recovery on the clone, checking **Pulse R2 Recovery**, running `help` and a command, and exiting. Enable optional policy changes, such as `module.sig_enforce=1`, on a disposable clone first and verify that all required signed drivers load.

The supplied R18 report is a comparison input. R2 readiness depends on the owner's real payload, release keys, firmware, boot entries and target devices. Track each unresolved parity, trust or recovery gate before scheduling promotion.
