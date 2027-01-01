# HA VPN for Tasker 6.7.9 · v4.0.0

Run `node render-site.cjs` from the parent directory using the host’s private site.json. Transfer XML from `~/services/home-assistant/rendered/tasker/dist/`. The checked-in XML files use example values. Choose **one** import. Both include the App Changed event, its task and the native Tailscale broadcasts. Neither requires creating a profile or attaching an exit task.

- **New phone** — copy `HA_VPN_v4.0.0.prj.xml`. In Tasker long-press the Home project icon on the bottom bar, choose Import Project and select the file. Disable Beginner Mode under Preferences → UI if the project bar is hidden. This adds the HA VPN project with HA Foreground, HA Foreground Change and HAClip.
- **Existing phone with working HAClip** — disable the previous Home Assistant VPN profiles. Import only `HA_VPN_v4.0.0.prf.xml` from Profiles → long-press Profiles → Import Profile. Keep the existing HAClip. If HA Foreground or HA Foreground Change already exists, back it up and rename the old copy first.

Enable HA Foreground, save and leave Tasker. The App Changed package filter must be empty to detect leaving HA. Tasker checks the package locally and keeps no log of other app names. Give Tasker Usage Access if using Usage Stats for App Check Method. Tailscale must already be authorised and Home Assistant Companion configured for this home. A new phone also requires its own push target in the Home Assistant automation.

## Check on device

With Tailscale off and mobile data on, open Home Assistant and check for HA detected and HA: connect requested. Leave for over ten seconds and verify Tailscale disconnects. Repeat with a quick return, home Wi-Fi, a manually connected VPN and a camera notification. The app profile handles direct launches. HAClip waits for the private server before opening the notification path. The notification URI is `deep-link://tasker://assistantactions?task=HAClip&par1={{ video.clip }}`.

The rendered automation uses the home SSID, MAIN LAN addresses and private HTTPS hostname from the local settings file. No login credentials are embedded. A reachability failure can misidentify a manually connected VPN as down. Only requests marked by %HAStartedVPN are candidates for automatic disconnection. The v4 project import was confirmed on the Pixel 7. Retest on new devices.

## Rebuild and verify

Run from this directory with Node.js and xmllint. No original exports, credentials or npm packages are needed.

```sh
node build.cjs
node test.cjs
node test-foreground.cjs dist/HA_VPN_v4.0.0.prj.xml
node test-foreground.cjs dist/HA_VPN_v4.0.0.prf.xml
```

Keep source and dist files together in Git. To roll back, disable the new profile before restoring a prior project. The tests check XML structure, task references, the embedded scripts and simulated behaviour. They do not run the Android importer.

## Camera notification actions

Both buttons run HAClip. Watch recording uses the original event path. View live uses the same path with the year set to 0000, which cannot occur in a real recording. Home Assistant's security-clip panel v4 interprets this value before any recording lookup and opens the matching camera. This lets existing v4.0.0 phone imports use both actions. Test the panel and installed route format from the parent directory with `node test-clip.cjs`.
