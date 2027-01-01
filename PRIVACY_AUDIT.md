# Privacy audit

Audit date: 2027-01-01. This is an engineering record for the policy draft, not a
legal-compliance certification. It is outside the published `docs/` directory.

## Scope

- App repository: `mblayman/workouts`, commit
  `b00aabd106b51fac4b63f5ef1a24d258d7dc0e66`, clean at audit start.
- Website repository: `mblayman/equipped-workouts-site`, starting commit
  `d83c6e6aff257decf72c7db35fd23996a17757ec`, clean at audit start.
- Reviewed production source, manifest and backup resources, dependency
  declarations, and existing release manifest/dependency text outputs. Existing
  build outputs were corroborating evidence only; their freshness was not proved.
- No app builds, runtime network capture, device access, personal database access,
  backup/restore tests, or Play Console checks were performed for this audit.
- App paths below are relative to the separate `workouts` repository.

## Local data and its use

`data/src/androidMain/kotlin/com/mblayman/workouts/data/AndroidDatabase.kt:5-11`
opens `workouts.db` through Android's private application database path.
`data/src/shared/kotlin/com/mblayman/workouts/data/WorkoutsDatabase.kt:34-77`
enumerates the entities and uses Room with bundled SQLite.

Stored categories include equipment type/weight/unit/quantity; custom exercise
names and requirements; enabled state, targets and approved loads; generated
plans and frozen exercise/load snapshots; workouts, set status and timestamps;
and user-confirmed repetitions, durations or round trips. Equipment weights are
not body-weight measurements. No profile/contact field or workout-notes field
was found, but custom exercise names can contain arbitrary personal text.

Evidence: the `equipment/Equipment.kt`, `exercise/Exercise.kt`,
`exercise/ExerciseEquipmentOption.kt`, `setup/ExerciseSetup.kt`,
`plan/RoutineModels.kt`, `plan/WorkoutPlan.kt`, and `workout/` entity files under
`data/src/shared/kotlin/com/mblayman/workouts/data/`.

The application container and generator use local DAOs and bundled definitions,
not a remote catalog or AI service:
`app/src/main/java/com/mblayman/workouts/WorkoutsApplication.kt:21-38` and
`data/src/shared/kotlin/com/mblayman/workouts/data/plan/RoutineGenerator.kt:14-27`.
Navigation and exercise-list filtering also use Android/Compose saved state.

## Networking and third parties

- The source manifest requests no platform permissions, including `INTERNET`:
  `app/src/main/AndroidManifest.xml:1-28`.
- Existing packaged release manifest text confirms no Internet request. It adds
  AndroidX's signature-protected dynamic-receiver permission, Startup, Room,
  EmojiCompat, and profile-installation components. This is not evidence of a
  verified signed or Play-delivered artifact.
- No app HTTP client, server endpoint, WebView, browser/share intent, analytics,
  advertising, third-party crash uploader, Health Connect, or wearable integration
  was found in production code and declared/resolved runtime dependencies.
  Dependency declarations: `app/build.gradle.kts:46-73`,
  `data/build.gradle.kts:32-48`, and `gradle/libs.versions.toml:18-45`.
- AndroidX EmojiCompat's default initializer can request an emoji font from a
  system font provider. A provider can download fonts independently of the app's
  Internet permission. This is not evidence of workout-data upload. Platform and
  Play diagnostics are also outside an app-SDK-only audit.
- Shop is hidden and its reserved screen has no products or merchant links:
  `app/src/main/java/com/mblayman/workouts/ui/WorkoutsApp.kt:290-313,326-359`.
  Future affiliate services are not current data recipients.

## Backup is enabled

`app/src/main/AndroidManifest.xml:5-8` sets `allowBackup="true"` and references
both backup resources. `app/src/main/res/xml/backup_rules.xml` has an empty
`full-backup-content` element. `app/src/main/res/xml/data_extraction_rules.xml`
has an empty `cloud-backup` element and no device-transfer section. There are no
database exclusions or app-specific encryption prerequisites.

Android's default rules make the normal database directory eligible for cloud
backup and device transfer. A missing device-transfer section does not disable
transfer. The OS can perform these operations without the app requesting
Internet permission. Whether backup occurs, succeeds, or restores depends on
device/provider settings and conditions. Do not promise that data never leaves
the device, that backups are guaranteed, or that deleting a record immediately
removes existing backup copies.

Reference: [Android Auto Backup documentation](https://developer.android.com/identity/data/autobackup).

## Retention and deletion boundaries

- Completed-workout deletion removes the workout, its linked plan, actual sets,
  results, loads, and outcomes, but not other workouts, setup, inventory, or
  unrelated unstarted previews. Evidence:
  `app/src/main/java/com/mblayman/workouts/ui/workout/WorkoutDetailsViewModel.kt:144-168`,
  `data/src/shared/kotlin/com/mblayman/workouts/data/workout/WorkoutDao.kt:60-61`,
  entity ownership cascades, and the existing test source
  `data/src/jvmTest/kotlin/com/mblayman/workouts/data/workout/WorkoutRepositoryTest.kt:458-505`.
- Removing equipment deletes its inventory row, not saved load snapshots or
  approved-load values. Custom-exercise deletion removes its definition, options,
  and setup, while planned and historical snapshots survive with null source links.
  Built-in exercises cannot be deleted through the UI. Turning In Use off is not
  deletion. Evidence: `exercise/ExerciseDao.kt:39-40`,
  `setup/ExerciseSetupDao.kt:54-55,87-99`, and the entity foreign keys under
  `data/src/shared/kotlin/com/mblayman/workouts/data/`.
- Generation persists unstarted previews. Regenerate retains the previous plan;
  leaving preview changes navigation only. No production caller of the available
  unstarted-plan discard method or automatic expiry was found. Evidence:
  `data/src/shared/kotlin/com/mblayman/workouts/data/plan/RoutineDao.kt:63-120`,
  `plan/WorkoutPlanDao.kt:29-30`, and
  `app/src/main/java/com/mblayman/workouts/ui/WorkoutsApp.kt:207-240`.
- No in-app clear-all control or secure-erasure procedure was found. Android's
  app-storage controls are the route for clearing all local records. Local
  clearing, uninstalling, archiving, and provider backup retention are distinct;
  do not promise that uninstall removes every copy or prevents later restoration.

## Website

The static site has no JavaScript, analytics, forms, tracking pixels, external
font loads, or third-party embeds. Its images, font, and stylesheet are local.
Privacy-policy references are ordinary external links, not embedded services.

Live DNS resolved to GitHub Pages' four `185.199.*.153` addresses and HTTPS
returned `server: GitHub.com` on the audit date, consistent with Cloudflare
DNS-only configuration rather than its HTTP proxy. No claim about DNS-provider
logging or its retention is inferred from this check.

GitHub explicitly states that Pages logs and stores visitors' IP addresses for
security purposes. Do not describe the website as collecting no information.

References:

- [GitHub Pages data collection](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection)
- [GitHub Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement)
- [AndroidX EmojiCompat initializer](https://github.com/androidx/androidx/blob/androidx-main/emoji2/emoji2/src/main/java/androidx/emoji2/text/EmojiCompatInitializer.java)

## Publisher and privacy contact

- The user selected **Layman Works** as the publishing name. This is a brand name,
  not a claim that a company or LLC has been incorporated.
- The user supplied `contact@equippedworkouts.com` and reports configuring it as a
  forwarding address in Cloudflare. Delivery and forwarding were not tested, at
  the user's request. Replies from a personal email address are explicitly accepted.
- Voluntary email introduces a separate data path: Cloudflare forwards the sender
  address, message, and attachments to the destination provider and developer's
  mailbox. These implementation details remain in this audit, not the public
  policy. The contact section identifies the address and use of messages to handle
  inquiries without listing routine email vendors or personal-reply details.
  No destination mailbox address, deletion deadline, or general support commitment
  is published.

## Before final publication

- Review the draft wording, then replace the draft status/date and remove its
  `noindex` instruction only when the policy is approved for final use.
- Recheck the signed, optimized, Play-delivered app's merged permissions,
  dependencies, backup rules, and behavior. Reconcile the policy with the Play
  disclosures; the current source audit is not a Data safety certification.
- Verify the deployed `/privacy/` URL before linking it from the app or listing.
  This task adds website navigation only; it does not add an Android About link.

## Draft verification

- `mise run verify`: seven HTTP/content tests passed, including both pages' links
  and assets, the homepage footer route, return-home links, draft status, and
  exclusion of this audit document from the published directory.
- `mise run verify-browser`: passed at 1440, 820, 761, 760, 390, 360, and 320 pixels.
  Actual pointer clicks opened privacy from the homepage footer and returned home.
  Checked overflow, typography, draft visibility, images, and footer touch targets.
- Browser-observed HTTP resource requests stayed on the site origin; cookies,
  local storage, and session storage were empty. This does not inspect or disable
  hosting-provider logs or prove the behavior of a future deployment.
- Reviewed desktop and phone privacy-page screenshots and homepage footer
  screenshots. These checks do not replace final app-artifact verification.
