# Expo mobile release

**Trigger** A React Native change needs a new binary or an OTA update.

**On-demand skills** Run `agents-kit route "Expo React Native release testing"`. Load one mobile guide and the applicable QA guide.

## Execution

1. Inspect `configs/workflows/templates/expo-app-config.json` and project settings with `read_file` (<= 80 lines). Check bundle IDs, version codes, runtime version, permissions and update channel. Native changes require a compatible build.
2. Use `edit_file` for release metadata. Delegate state or test fixes to `codex-dispatch --role impl --worktree --scope src/state,tests` with exact owned paths. Keep signing material in the build service.
3. Test cold start, offline recovery, deep links and upgrades on iOS and Android. Check source maps against the release identifier and verify crash symbolication.
4. After approval, run `eas build --platform all --profile production` for binaries. Distribute the exact tested builds to internal tracks first. Stage rollout and monitor crash-free sessions.

## Verification gate

Run `npx expo-doctor`, `npm run lint` and `npm test`. Record device, OS, build IDs and smoke outcomes. Halt on crashes. Revert only to a runtime-compatible update or a known good binary.
